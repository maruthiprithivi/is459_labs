FROM nginx:1.30-alpine
# Alpine's latest security fixes, which can be newer than the base image
RUN apk upgrade --no-cache
COPY index.html /usr/share/nginx/html/index.html
EXPOSE 80
