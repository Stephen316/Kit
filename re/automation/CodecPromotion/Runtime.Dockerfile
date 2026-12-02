ARG BaseImage
FROM ${BaseImage}
COPY . /opt/kit-runtime
RUN python -c "import shutil, sysconfig; shutil.copytree('/opt/kit-runtime', sysconfig.get_path('purelib'), dirs_exist_ok=True)"
