# Model D ranker for any Docker host (Hugging Face Space with a paid plan, Google Cloud Run, a VPS).
# Build from the project folder after training:
#   docker build -f deploy/server/Dockerfile -t pol-ranker .
#   docker run -p 7860:7860 pol-ranker
FROM python:3.12-slim
WORKDIR /srv
ENV PIP_NO_CACHE_DIR=1 HF_HOME=/srv/hf PYTHONPATH=/srv/src
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch
COPY deploy/server/requirements.txt .
RUN pip install -r requirements.txt
# Download BGE-M3 into the image so a restart does not download 2 GB again
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-m3')"
COPY src/pol ./src/pol
COPY ml/models/best.joblib ./ml/models/best.joblib
EXPOSE 7860
CMD ["uvicorn", "pol.rank_api:app", "--host", "0.0.0.0", "--port", "7860"]
