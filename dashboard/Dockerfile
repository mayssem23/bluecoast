# BlueCoast dashboard image (Q3). Same base image as Lab 6.
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

# dependencies first: this layer is cached when only the code changes
COPY requirements.txt .
RUN pip install -r requirements.txt

# application code (passwords are NOT copied: they come from environment variables)
COPY app.py .
COPY lib ./lib
COPY .streamlit ./.streamlit

# non-root user; /logs is the access log (a named volume in compose)
RUN useradd -m app && mkdir /logs && chown app /logs
USER app

EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request as u; u.urlopen('http://localhost:8501/_stcore/health')"

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
