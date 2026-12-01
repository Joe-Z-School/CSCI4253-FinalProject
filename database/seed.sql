-- ==========================================
-- Approved Assessment Targets
-- ==========================================

INSERT INTO targets (name, ip_address, location, description)
VALUES
    ('GCP Target', '10.128.0.2', 'us-central1',
        'Dedicated GCP VM running iperf3 server');


-- ==========================================
-- Assessment Agents
-- ==========================================

INSERT INTO agents (name, location)
VALUES
    ('Worker US West', 'us-west1'),
    ('Worker Europe West', 'europe-west1'),
    ('Worker Asia Northeast', 'asia-northeast1');
