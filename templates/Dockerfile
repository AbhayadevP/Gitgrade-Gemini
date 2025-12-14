# Simple Dockerfile to serve a static site using nginx
FROM nginx:alpine

# Remove default nginx content
RUN rm -rf /usr/share/nginx/html/*

# Copy site content
COPY . /usr/share/nginx/html

# Expose port
EXPOSE 80

CMD ["/usr/sbin/nginx", "-g", "daemon off;"]