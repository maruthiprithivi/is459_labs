FROM nginx:1.30-alpine
# The latest security fixes, and no curl: this page doesn't need it
RUN apk upgrade --no-cache && apk del --no-cache curl
COPY index.html /usr/share/nginx/html/index.html
EXPOSE 80
