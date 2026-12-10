-- Esquema inicial. Se aplica una sola vez al crear el volumen de PostgreSQL
-- (docker-entrypoint-initdb.d). Parte 2 agrega la tabla `aviso`.

CREATE TABLE factura (
    factura       TEXT PRIMARY KEY,
    empresa       TEXT NOT NULL DEFAULT '',
    pais          TEXT NOT NULL DEFAULT '',
    cliente       TEXT NOT NULL DEFAULT '',
    moneda        CHAR(3) NOT NULL,
    monto         NUMERIC(18,2) NOT NULL,
    fecha_emision TEXT NOT NULL DEFAULT ''
);

CREATE TABLE pago (
    id          BIGSERIAL PRIMARY KEY,
    transaccion TEXT NOT NULL,
    fecha       TEXT NOT NULL DEFAULT '',
    referencia  TEXT NOT NULL,
    moneda      CHAR(3) NOT NULL,
    monto       NUMERIC(18,2) NOT NULL,
    estado      TEXT NOT NULL,
    comision    NUMERIC(18,2) NOT NULL DEFAULT 0,
    origen      TEXT NOT NULL DEFAULT 'csv',
    creado_en   TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_pago_transaccion UNIQUE (transaccion),
    CONSTRAINT ck_pago_estado CHECK (estado IN ('aprobado', 'rechazado', 'reembolso')),
    CONSTRAINT ck_pago_origen CHECK (origen IN ('csv', 'aviso'))
);
CREATE INDEX ix_pago_referencia ON pago (referencia);

CREATE TABLE conciliacion (
    id            BIGSERIAL PRIMARY KEY,
    creada_en     TIMESTAMPTZ NOT NULL DEFAULT now(),
    resultado_csv TEXT NOT NULL
);

-- Parte 2: cada aviso recibido y su resultado (también los rechazados y duplicados).
CREATE TABLE aviso (
    id             BIGSERIAL PRIMARY KEY,
    recibido_en    TIMESTAMPTZ NOT NULL DEFAULT now(),
    cuerpo         TEXT NOT NULL,
    firma          TEXT NOT NULL DEFAULT '',
    transaccion    TEXT,
    resultado      TEXT NOT NULL,
    motivo         TEXT,
    asiento        JSONB,
    estado_factura TEXT,
    CONSTRAINT ck_aviso_resultado CHECK (resultado IN ('aceptado', 'duplicado', 'rechazado'))
);
CREATE INDEX ix_aviso_transaccion ON aviso (transaccion);
