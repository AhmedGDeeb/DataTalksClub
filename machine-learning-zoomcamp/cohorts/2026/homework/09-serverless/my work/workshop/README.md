# README — Homework 9: Serverless Deep Learning (Hair Classifier on AWS Lambda)

## Overview

This homework packages the **straight-vs-curly hair classifier** (trained earlier in the course) behind an **AWS Lambda-compatible handler**, runs it locally inside a Lambda container, and exposes it as a web service. The model, external-data file, and sample image are frozen by **SHA-256 checksums**, so every step below is reproducible.

**What was done:**

- Loaded the checksummed ONNX model with ONNX Runtime and inspected its graph interface.
- Reproduced the exact image preprocessing (200×200 bilinear resize, RGB, NCHW, ImageNet mean/std, float32).
- Ran local ONNX inference on the frozen `sample.jpeg`.
- Wrote a `lambda_handler` that accepts both direct events and API Gateway-style events.
- Built a Lambda-compatible Docker image from the AWS Python 3.13 base image and invoked it locally.
- (Optional) Deployed the image to Amazon ECR and created a Lambda function from it, exposed via API Gateway.

---

## Repository Layout

```
09-serverless/homework/
├── hair_classifier_v1.onnx          # checksummed ONNX model
├── hair_classifier_v1.onnx.data     # checksummed external weights
├── sample.jpeg                      # checksummed 1024×1024 RGB test image
├── asset_manifest.json              # SHA-256 checksums + graph interface
├── requirements.txt                 # pinned local deps
├── lambda_function.py               # handler + preprocessing + inference
├── Dockerfile                       # Lambda container image (Python 3.13)
├── test.py                          # invokes the local container
└── smoke_test.py                    # local handler smoke test
```

---

## 1. Download and Verify the Frozen Assets

```bash
PREFIX="https://github.com/alexeygrigorev/large-datasets/releases/download/hairstyle"
curl -fL -o hair_classifier_v1.onnx.data "${PREFIX}/hair_classifier_v1.onnx.data"
curl -fL -o hair_classifier_v1.onnx "${PREFIX}/hair_classifier_v1.onnx"
curl -fL -o sample.jpeg "https://habrastorage.org/webt/yf/_d/ok/yf_dokzqy3vcritme8ggnzqlvwa.jpeg"

sha256sum hair_classifier_v1.onnx hair_classifier_v1.onnx.data sample.jpeg
```

Compare each hash against `asset_manifest.json`. The ONNX file and its `.data` companion **must stay side by side with these exact names**. The sample image is a 1024×1024 RGB JPEG. Because all three assets are checksummed and CPU inference is used, results are deterministic.

Install pinned dependencies:

```bash
python -m pip install -r requirements.txt
```

---

## 2. Model Interface (Questions 1–2)

Loading the model with ONNX Runtime shows:

- **Input node:** `input`, shape `(batch, 3, 200, 200)`
- **Output node:** `output` — a single float, the probability of the **straight** class (`straight = 1`)

| Question | Answer |
|---|---|
| Q1 — output node name | `output` |
| Q2 — target size | `200x200` |

---

## 3. Preprocessing (Question 3)

Preprocessing is part of the model interface, not an afterthought:

```python
image = image.resize((200, 200), Image.Resampling.BILINEAR)
array = np.asarray(image, dtype=np.float32) / 255.0
array = (array - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
array = np.transpose(array, (2, 0, 1))[None, ...]   # NCHW
```

Bilinear interpolation, RGB conversion, channel order, ImageNet mean/std normalization, and float32 conversion are all fixed. The first normalized R-channel value is:

**Q3 = −1.073**

> Historical note: in 2025 one homework left interpolation implicit and another used NEAREST, which made the first pixel and model output disagree. Here both modules explicitly use **bilinear**.

---

## 4. Local ONNX Inference (Question 4)

```python
session = ort.InferenceSession("hair_classifier_v1.onnx", providers=["CPUExecutionProvider"])
output = session.run(["output"], {"input": prepare_image(download_image(SAMPLE_URL))})[0]
```

**Q4 = 0.09**

Local inference uses the checksummed model, the checksummed image, and the same preprocessing as the container — so the two paths must agree.

---

## 5. Lambda Handler

`lambda_function.py` implements the complete handler. It accepts **either** a direct event **or** an API Gateway-style event:

```json
{ "image_url": "https://habrastorage.org/webt/yf/_d/ok/yf_dokzqy3vcritme8ggnzqlvwa.jpeg" }
```

It returns HTTP **200** with a JSON body containing `straight_probability` and the boolean `straight` prediction:

```json
'{"straight_probability": 0.7276972532272339, "straight": true}'}
```

Test it locally:

```bash
python smoke_test.py
```

---

## 6. Container (Questions 5–6)

Build the Lambda-compatible image:

```bash
docker build -t mlzoomcamp-2026-serverless .
docker run --rm -p 9000:8080 mlzoomcamp-2026-serverless
```

![Docker build output](docker-build.png)

Invoke it from another terminal:

```bash
curl -s \
  -XPOST 'http://localhost:9000/2015-03-31/functions/function/invocations' \
  -H 'Content-Type: application/json' \
  -d '{"image_url":"https://habrastorage.org/webt/yf/_d/ok/yf_dokzqy3vcritme8ggnzqlvwa.jpeg"}'
```

or run `python test.py`.

![Container running and test results side by side](images/docker-run-and-test.png)

The Dockerfile:

- uses the **AWS Lambda Python 3.13** base image,
- installs the exact runtime dependencies from `requirements-lambda.txt`,
- copies the **same checksummed ONNX pair** — it does not substitute an empty or different model.

| Question | Answer |
|---|---|
| Q5 — runtime base image | `public.ecr.aws/lambda/python:3.13` |
| Q6 — container `straight_probability` | `0.09` (matches Q4) |

The local image's displayed size is **not graded** — it depends on architecture, Docker version, and cached layers.

---

## 7. Optional AWS Deployment

The local container invocation is the reproducible path; the AWS step is optional and not graded. To deploy:

1. Push the image to **Amazon ECR** and note the immutable image **digest**.
2. Create a Lambda function from the container image.
3. Raise the **timeout** (e.g., 30 s) and **memory** (e.g., 1024 MB) so the first cold start can load the model.
4. Expose the function through **API Gateway** (REST API, `POST /predict`).

---

## 8. Results Summary

| Question | Answer |
|---|---|
| Q1 — output node name | `output` |
| Q2 — target size | `200x200` |
| Q3 — first normalized R value | `−1.073` |
| Q4 — local ONNX probability | `0.09` |
| Q5 — Lambda base image | `public.ecr.aws/lambda/python:3.13` |
| Q6 — container probability | `0.09` |
| Q7 — practical idea | Freeze preprocessing and pin assets by checksum; test the container locally before deploying. |

---

## 9. Key Lessons

- **Preprocessing is part of the model interface.** A tiny change in interpolation, channel order, or normalization silently changes predictions.
- **Checksums make "works on my machine" into "works everywhere, verifiably."** Verifying SHA-256 hashes before inference caught a mismatched `sample.jpeg` that produced `0.728` instead of `0.09`.
- **Local-container parity is a deployment gate.** Running the same request through the local handler and the container and comparing outputs catches packaging errors before AWS.
- **Serverless is cheap for low traffic and scales per request.** Lambda charges only for compute time, and API Gateway turns the function into a web service without managing servers.

---

## 10. Learning in Public

Shared this homework on LinkedIn/X with `#mlzoomcamp`, tagging Alexey Grigorev / DataTalksClub, describing how I reproduced the ONNX preprocessing, tested the Lambda-compatible handler, and invoked the container locally without needing a cloud account.

---

## 11. Submission

Results submitted at: `https://courses.datatalks.club/ml-zoomcamp-2026/homework/hw09`

Numeric answers use the precision and tolerance stated in each question.