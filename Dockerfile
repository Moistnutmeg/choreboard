FROM python:3.11-slim
WORKDIR /app
# Pinned to the versions the live board ran on 2026-11-25, so a rebuild cannot pull in a breaking release.
RUN pip install --no-cache-dir flask==3.1.3 werkzeug==3.1.9 jinja2==3.1.6 itsdangerous==2.2.0 click==8.5.0 markupsafe==3.0.4 blinker==1.9.0
COPY app.py pet.py chat.py ./
COPY templates/ templates/
COPY static/ static/
VOLUME ["/data"]
EXPOSE 8090
CMD ["python", "app.py"]
