FROM node:22-alpine
WORKDIR /app
COPY sync/server.mjs ./server.mjs
ENV PORT=8080 DADOS=/data
EXPOSE 8080
CMD ["node", "server.mjs"]
