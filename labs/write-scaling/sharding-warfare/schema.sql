CREATE TABLE IF NOT EXISTS location_events (
    event_id BIGINT PRIMARY KEY,
    driver_id BIGINT NOT NULL,
    region TEXT NOT NULL,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    recorded_at TIMESTAMPTZ DEFAULT NOW()
);
