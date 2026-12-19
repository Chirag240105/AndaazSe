# Build context is ./src (see template.yaml Metadata.DockerContext), so both
# the shared package and this stage's app.py are available.
FROM public.ecr.aws/lambda/python:3.12

# ffmpeg is not in the Lambda Python base image.
RUN dnf install -y ffmpeg-free ||     (dnf install -y https://download1.rpmfusion.org/free/el/rpmfusion-free-release-$(rpm -E %rhel).noarch.rpm &&      dnf install -y ffmpeg ffmpeg-libs)

COPY stages/sample_frames/requirements.txt ${LAMBDA_TASK_ROOT}/requirements.txt
RUN pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt

COPY shared ${LAMBDA_TASK_ROOT}/shared
COPY stages/sample_frames/app.py ${LAMBDA_TASK_ROOT}/app.py

CMD ["app.handler"]
