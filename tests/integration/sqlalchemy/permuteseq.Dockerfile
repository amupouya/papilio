FROM postgres:17-bookworm AS build

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential ca-certificates curl unzip postgresql-server-dev-17 \
    && rm -rf /var/lib/apt/lists/*

RUN curl --fail --silent --show-error --location --retry 3 \
        https://api.pgxn.org/dist/permuteseq/1.2.2/permuteseq-1.2.2.zip \
        --output /tmp/permuteseq.zip \
    && echo '4ba7ee03b3a4e828c2d4826dfe4aa6ad988fc02e5f2ace09f3c2917374713d74  /tmp/permuteseq.zip' | sha256sum --check \
    && unzip -q /tmp/permuteseq.zip -d /tmp \
    && make -C /tmp/permuteseq-1.2.2 with_llvm=no \
    && make -C /tmp/permuteseq-1.2.2 with_llvm=no DESTDIR=/install install

FROM postgres:17-bookworm

COPY --from=build /install/ /
