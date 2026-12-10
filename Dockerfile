# docker build -t blockagent .
# The agent CLI goes in a derived image: docker build -t blockagent-codex -f Dockerfile.codex .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1

RUN python -m pip install --no-cache-dir numpy pillow

COPY src/blockagent /opt/blockagent/blockagent
COPY scripts/verify.py /opt/blockagent/scripts/verify.py
RUN echo /opt/blockagent > "$(python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')/blockagent.pth"

RUN cd /tmp && python -c "\
from blockagent import Build, check, view; \
b = Build('image test', size=(8, 8, 8)); \
b.box((1, 0, 1), (6, 4, 6), 'oak_planks'); \
b.door((3, 1, 6), facing='south'); \
assert check(b).ok; \
assert view(b, '/tmp/preview.png').stat().st_size > 0"

WORKDIR /work
