FROM debian:trixie
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential git ca-certificates wget file bc cpio rsync unzip \
    bzip2 xz-utils perl python3 python3-dev swig flex bison libssl-dev
RUN useradd -m -u 568 builder && mkdir /work /out && chown builder /work /out
COPY --chmod=755 watch.sh /usr/local/bin/watch.sh
USER builder
CMD ["watch.sh"]
