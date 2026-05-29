FROM node:22-alpine

WORKDIR /app

# TODO: Add a lockfile and switch to npm ci once dependencies are installed.
COPY package.json ./
RUN npm install

COPY . .

EXPOSE 3000

CMD ["npm", "run", "dev"]
