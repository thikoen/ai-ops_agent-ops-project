FROM python:3.13-slim
WORKDIR /service
ENV PYTHONUNBUFFERED=1 MCP_TRANSPORT=streamable-http MCP_HOST=0.0.0.0 PORT=8001
COPY mcp/crossref/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home appuser
COPY app/mcp_servers/crossref_server.py ./server.py
USER appuser
EXPOSE 8001
CMD ["python", "server.py"]
