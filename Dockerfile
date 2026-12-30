# Kaggle 公式イメージ（GPU 版）。リリース一覧: https://github.com/Kaggle/docker-python/releases
# タグは Makefile の KAGGLE_IMAGE_TAG で1か所管理する（`make image-check` でタグの存在を確認できる）
ARG KAGGLE_IMAGE_TAG=v174
FROM gcr.io/kaggle-gpu-images/python:${KAGGLE_IMAGE_TAG}

# 公式イメージは uv で構築されているので uv を優先し、無ければ pip を使う
RUN (command -v uv >/dev/null 2>&1 && uv pip install --system --no-cache "hydra-core>=1.3") \
    || pip install --no-cache-dir "hydra-core>=1.3"
