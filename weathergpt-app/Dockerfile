FROM node:22-alpine AS frontend
WORKDIR /build
COPY package*.json build.mjs ./
RUN npm ci
COPY frontend ./frontend
RUN npm run build
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend ./backend
COPY --from=frontend /build/dist ./dist
RUN mkdir data
EXPOSE 8780
CMD ["uvicorn","backend.app:app","--host","0.0.0.0","--port","8780"]
