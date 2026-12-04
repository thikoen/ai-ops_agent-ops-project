FROM python:3.13-slim
WORKDIR /service
ENV PYTHONUNBUFFERED=1 HOME=/home/appuser
COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 1000 --create-home appuser
COPY critic_server.py ./critic_server.py
USER appuser
EXPOSE 7860
CMD ["uvicorn", "critic_server:app", "--host", "0.0.0.0", "--port", "7860"]
