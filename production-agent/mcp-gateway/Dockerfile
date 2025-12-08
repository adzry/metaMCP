FROM node:20-alpine

# Set working directory
WORKDIR /app

# Copy package definition and install dependencies
COPY package.json ./
RUN npm install --production

# Copy source files
COPY server.mjs ./

EXPOSE 8080

CMD ["node", "server.mjs"]