FROM public.ecr.aws/lambda/python:3.13

RUN pip install onnxruntime pillow

COPY hair_classifier_v1.onnx hair_classifier_v1.onnx.data lambda_function.py ./

CMD [ "lambda_function.lambda_handler" ]