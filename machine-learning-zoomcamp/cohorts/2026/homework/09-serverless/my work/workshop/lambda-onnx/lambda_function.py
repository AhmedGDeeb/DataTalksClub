import json
import os
import numpy as np
import onnxruntime as ort
from PIL import Image
from io import BytesIO
from urllib import request

model_name = os.getenv("MODEL_NAME", "hair_classifier_v1.onnx")

session = ort.InferenceSession(model_name, providers=["CPUExecutionProvider"])
input_name = session.get_inputs()[0].name
output_name = session.get_outputs()[0].name  # "output"


def download_image(url):
    with request.urlopen(url, timeout=30) as response:
        return Image.open(BytesIO(response.read())).convert("RGB")


def prepare_image(image):
    image = image.resize((200, 200), Image.Resampling.BILINEAR)
    array = np.asarray(image, dtype=np.float32) / 255.0
    array = (array - np.array([0.485, 0.456, 0.406], dtype=np.float32)) / np.array(
        [0.229, 0.224, 0.225], dtype=np.float32
    )
    return np.transpose(array, (2, 0, 1))[None, ...]


def predict(image_url):
    X = prepare_image(download_image(image_url))
    result = session.run([output_name], {input_name: X})[0]
    prob = float(result[0][0])
    return {"straight_probability": prob, "straight": prob > 0.5}


def lambda_handler(event, context):
    if "body" in event:
        body = event["body"]
        payload = json.loads(body) if isinstance(body, str) else body
    else:
        payload = event
    return {"statusCode": 200, "body": json.dumps(predict(payload["image_url"]))}