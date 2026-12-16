FROM docker.io/nginx/nginx-unprivileged:stable-alpine-slim@sha256:2f4941bde3c236817a85477f838e0a327cca4f221a20d01bcd49d5b34153636f

USER root
RUN apk add --no-cache busybox=1.37.0-r32 busybox-binsh=1.37.0-r32 ssl_client=1.37.0-r32

COPY --chmod=0444 nginx.conf /etc/nginx/nginx.conf
COPY --chmod=0444 default.conf /etc/nginx/conf.d/default.conf
COPY --chmod=0444 index.html /srv/index.html
USER 101:101
ENTRYPOINT ["nginx"]
CMD ["-g", "daemon off;"]
