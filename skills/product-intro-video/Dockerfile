FROM node:22-bookworm-slim

WORKDIR /app

# RemotionのChrome Headless Shell、ffmpeg、CJK字幕用フォントを固定した汎用動画環境。
RUN apt-get update \
  && apt-get install -y --no-install-recommends \
    ca-certificates ffmpeg fonts-noto-cjk fontconfig \
    libnss3 libdbus-1-3 libatk1.0-0 libgbm1 libasound2 libxrandr2 libxkbcommon0 \
    libxfixes3 libxcomposite1 libxdamage1 libatk-bridge2.0-0 libpango-1.0-0 \
    libcairo2 libcups2 \
  && rm -rf /var/lib/apt/lists/* \
  && fc-cache -f

COPY package.json package-lock.json ./
RUN npm ci --omit=dev --no-audit --no-fund \
  && node -e "import('@remotion/renderer').then((r) => r.ensureBrowser()).then(() => console.log('remotion browser ready'))" \
  && npm cache clean --force

COPY scripts ./scripts
COPY references ./references
COPY examples ./examples
COPY agents ./agents
COPY SKILL.md ./.skill/SKILL.md

RUN mkdir -p /work && chown -R node:node /app /work
USER node

ENTRYPOINT ["node", "scripts/render.mjs"]
