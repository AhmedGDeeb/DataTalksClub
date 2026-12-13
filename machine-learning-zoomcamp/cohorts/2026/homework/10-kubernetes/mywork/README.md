Here is the comprehensive, step-by-step README based entirely on the exact commands and outputs from your `readme.txt` and screenshots. You can copy this directly into your submission.

***

# Homework 10: Kubernetes & Deployment - 2026 Cohort
**Date:** 13/12/2026  
**Environment:** Windows 11, Docker Desktop (v24.0.6), Python 3.14.7, kubectl (v1.27.2), kind (v0.33.0)

---

### Q1 - Local Container Schema
**Goal:** Run the container and `q6_test.py` to get the baseline probability.

**Commands:**
```powershell
# 1. Build the image (assumed done from previous steps, but needed for Kubernetes)
docker build -t zoomcamp-model:2026-hw10 .

# 2. Run the container
docker run --rm -p 9696:9696 zoomcamp-model:2026-hw10
```
*Output:*
```text
INFO:     Uvicorn running on http://0.0.0.0:9696 (Press CTRL+C to quit)
```

**In a second terminal:**
```powershell
python q6_test.py
```
*Output:*
```json
{'conversion_probability': 0.769799, 'conversion': True}
```

![Image 1: Docker run and python q6_test.py output](Q1.JPG)

**Answer:** `0.770` (rounded to three decimal places).

---

### Q2 - Environment Check
**Goal:** Verify `kind` and `kubectl` are installed.

**Commands:**
```powershell
kind --version
kubectl version --client
```
*Output:*
```text
kind version 0.33.0
Client Version: version.Info{Major:"1", Minor:"27", GitVersion:"v1.27.2", ...}
```

![Image 2: Version check outputs](Q2.JPG)

---

### Q3 - Kubernetes Primitives
**Answer:** **Pod** 
*(A Pod is the smallest deployable computing unit that Kubernetes creates and manages. It represents a single instance of a running process in your cluster.)*

---

### Q4 - Default Service Type
**Goal:** Create the cluster and check the default service type.

**Commands:**
```powershell
# 1. Create the cluster
kind create cluster --name mlzoomcamp-2026

# 2. Verify the cluster is running
kubectl cluster-info --context kind-mlzoomcamp-2026

# 3. List services in the new cluster
kubectl get services --context kind-mlzoomcamp-2026
```
*Output:*
```text
NAME         TYPE        CLUSTER-IP   EXTERNAL-IP   PORT(S)   AGE
kubernetes   ClusterIP   10.96.0.1    <none>        443/TCP   3m27s
```

![Image 4: Cluster creation](<Q3-create cluster.JPG>)

![Image 5: `kubectl get services`](<Q3-create done.JPG>)

![Image 6: type](<Q4-type.JPG>)

**Answer:** The TYPE is **ClusterIP**.

---

### Q5 - Load the Local Image
**Goal:** Load the local Docker image into the kind cluster.

**Commands:**
```powershell
kind load docker-image zoomcamp-model:2026-hw10 --name mlzoomcamp-2026
```
*Output:*
```text
Image: "zoomcamp-model:2026-hw10" with ID "sha256:e32783b56458..." not yet present on node "mlzoomcamp-2026-control-plane", loading...
```

![Image 7: `kind load` command](Q6-setup.JPG)

**Answer:** The command is **`kind load docker-image`**.

---

### Q6 - Deploy the API
**Goal:** Apply the deployment and find the container port.

**Commands:**
```powershell
# 1. Go to the manifest folder
cd cohorts\2026\homework\10-kubernetes\workshop\k8s

# 2. Apply the deployment
kubectl apply -f deployment.yaml --context kind-mlzoomcamp-2026

# 3. Wait for rollout
kubectl rollout status deployment/clothing-classifier --context kind-mlzoomcamp-2026

# 4. Find the container port in the manifest
Select-String -Path deployment.yaml -Pattern "containerPort"
```
*Output:*
```text
deployment.apps/clothing-classifier unchanged
deployment "clothing-classifier" successfully rolled out
deployment.yaml:22:        - containerPort: 9696
```
**Answer:** **9696**

![Image 8: Deployment rollout and Select-String output](Q6.JPG)

---

### Q7 - Expose the Deployment
**Goal:** Apply the service, find the selector, and verify end-to-end.

**Commands:**
```powershell
# 1. Apply the service
kubectl apply -f service.yaml --context kind-mlzoomcamp-2026

# 2. Check the service selector
kubectl get service clothing-classifier --context kind-mlzoomcamp-2026 -o jsonpath="{.spec.selector}"

# 3. Forward the port
kubectl port-forward service/clothing-classifier 9696:80 --context kind-mlzoomcamp-2026
```
*Output:*
```text
{"app":"clothing-classifier"}
Forwarding from 127.0.0.1:9696 -> 9696
Handling connection for 9696
```

**In a second terminal:**
```powershell
cd ../05-deployment
python q6_test.py
```
*Output:*
```json
{'conversion_probability': 0.769799, 'conversion': True}
```
**Answer:** The selector is **`app: clothing-classifier`**.

![Image 9: Service endpoints, selector, and successful port-forward test](Q7.JPG)

---

### Q8 - HPA Configuration
**Goal:** Apply the HPA and find the `maxReplicas` value.

**Commands:**
```powershell
# 1. Apply the HPA
kubectl apply -f hpa.yaml --context kind-mlzoomcamp-2026

# 2. Check the HPA details
kubectl get hpa clothing-classifier-hpa --context kind-mlzoomcamp-2026

# 3. Extract maxReplicas specifically
kubectl get hpa clothing-classifier-hpa --context kind-mlzoomcamp-2026 -o jsonpath="{.spec.maxReplicas}"
```
*Output:*
```text
horizontalpodautoscaler.autoscaling/clothing-classifier-hpa unchanged
NAME                      REFERENCE                        TARGETS              MINPODS   MAXPODS   REPLICAS   AGE
clothing-classifier-hpa   Deployment/clothing-classifier   cpu: <unknown>/50%   2         10        2          54s
10
```
**Answer:** **10**

![Image 9: HPA apply and jsonpath output](Q8.JPG)

---

### Q9 - Reflection
**Goal:** Describe one practical idea taken from this module.

**Answer:**
> One practical idea I took from this module is that splitting a model deployment into separate components — a lightweight gateway for pre/post-processing and a dedicated inference service — lets you scale and place each part independently, running the cheap CPU work on ordinary nodes and the expensive inference on GPU nodes only where it pays off. I also learned that Kubernetes makes this practical through deployments and services, but that the details matter: a Service only routes traffic when its selector matches the pod labels, and `targetPort` must match the port the application actually listens on, which is exactly the kind of mismatch that cost me time when the probes kept hitting port 8080 while the app was on 9696. Testing locally with kind and using `kubectl describe pod` to read the Events gave me a concrete debugging workflow I can reuse for any containerized service.