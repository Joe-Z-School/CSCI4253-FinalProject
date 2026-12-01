import os
import logging
import psycopg
from psycopg.rows import dict_row
import redis
import json
from dotenv import load_dotenv

# Load environment variables first
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '.'))
load_dotenv(os.path.join(BASE_DIR, '.env'))

from assessments.tcp_connectivity import run_tcp_connectivity
from assessments.latency import run_latency
from assessments.packetloss import run_packetloss
from assessments.throughput import run_throughput


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Worker configuration
WORKER_LOCATION = os.getenv("WORKER_LOCATION")
WORKER_AGENT_ID = os.getenv("WORKER_AGENT_ID")

if not WORKER_LOCATION:
    raise ValueError("WORKER_LOCATION must be configured")

if not WORKER_AGENT_ID:
    raise ValueError("WORKER_AGENT_ID must be configured")

WORKER_AGENT_ID = int(WORKER_AGENT_ID)

# Regional Redis queue
redisListName = f"assessment_queue:{WORKER_LOCATION}"

redisClient = redis.Redis(
    host=os.getenv("REDIS_HOST", "localhost"),
    port=int(os.getenv("REDIS_PORT", 6379)),
    password=os.getenv("REDIS_PASSWORD"),
    db=0,
    decode_responses=True,
    socket_timeout=None,
    socket_connection_timeout=5
)

logging.info(
    f"Worker {WORKER_AGENT_ID} listening on {redisListName}"
)

def get_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        # Get the connection as a dictionary for ease of use
        row_factory=dict_row
    )

def update_assessment_failed(assessment_id, error_message):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE assessments
                SET status = 'failed',
                    completed_at = CURRENT_TIMESTAMP,
                    error_message = %s
                WHERE assessment_id = %s
                AND status = 'running';
            """, (error_message, assessment_id))

def update_assessment_status(assessment_id):

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE assessments
                SET status = 'completed',
                    completed_at = CURRENT_TIMESTAMP
                WHERE assessment_id = %s
                AND status = 'running'
                RETURNING assessment_id, status, completed_at;
            """, (assessment_id,))

            updated_assessment = cursor.fetchone()

            if updated_assessment:
                logging.info(f"Successfully updated assessment: {updated_assessment}")
            else:
                logging.warning(
                    f"No assessment updated for ID {assessment_id}. "
                    "Check whether the record exists and has running status."
                )

            conn.commit()

def store_results(assessment_id, results):
    with get_connection() as conn:
        with conn.cursor() as cursor:

            for test_type, data in results.items():
                for entry in data:

                    cursor.execute("""
                        INSERT INTO assessment_results (
                            assessment_id,
                            port,
                            test_type,
                            metric_name,
                            metric_value,
                            unit,
                            details
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s);
                    """, (
                        assessment_id,
                        entry.get('port'),
                        test_type,
                        entry['metric_name'],
                        entry['metric_value'],
                        entry['unit'],
                        json.dumps(entry)
                    ))

        # Commit all results to database
        conn.commit()

    # Mark the assessment complete when the results are stored
    update_assessment_status(assessment_id)

while True:
    queuename, assessment_request = redisClient.brpop(redisListName, timeout=0)

    if assessment_request is None:
        continue

    if assessment_request:
        assessment_id = json.loads(assessment_request)['assessment_id']
        logging.info(f"Processing assessment {assessment_id}")
        

        # Get the assessment from the database:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE assessments
                    SET status = 'running',
                    started_at = CURRENT_TIMESTAMP
                    WHERE assessment_id = %s
                    AND agent_id = %s
                    AND status = 'pending'
                    RETURNING assessment_id;
                    """, (assessment_id, WORKER_AGENT_ID))
                conn.commit()

                claimed_assessment = cursor.fetchone()
                if not claimed_assessment:
                    logging.warning(f"Assessment {assessment_id} was not claimed, possibly already running.")
                    continue

                cursor.execute("""
                    SELECT
                        a.assessment_id,
                        a.status,
                        t.name AS target_name,
                        host(t.ip_address) AS target_ip,

                        COALESCE(
                            (
                                SELECT ARRAY_AGG(at.test_type)
                                FROM assessment_tests at
                                WHERE at.assessment_id = a.assessment_id
                            ),
                            ARRAY[]::VARCHAR[]
                        ) AS test_types,

                        COALESCE(
                            (
                                SELECT ARRAY_AGG(ap.port)
                                FROM assessment_ports ap
                                WHERE ap.assessment_id = a.assessment_id
                            ),
                            ARRAY[]::INTEGER[]
                        ) AS ports

                    FROM assessments a
                    JOIN targets t ON a.target_id = t.target_id
                    WHERE a.assessment_id = %s;
                """, (assessment_id,))

                assessment = cursor.fetchone()
                logging.info(f"Fetched assessment: {assessment}")

                try:
                    results = {}

                    if 'tcp_connectivity' in assessment['test_types']:
                        tcp_results = run_tcp_connectivity(assessment['target_ip'], assessment['ports'])
                        results['tcp_connectivity'] = tcp_results
                        logging.info(f"Ran TCP connectivity test for assessment {assessment['assessment_id']}")

                    if 'latency' in assessment['test_types']:
                        latency_results = run_latency(assessment['target_ip'])
                        results['latency'] = latency_results
                        logging.info(f"Ran latency test for assessment {assessment['assessment_id']}")

                    if 'throughput' in assessment['test_types']:
                        throughput_results = run_throughput(assessment['target_ip'])
                        results['throughput'] = throughput_results
                        logging.info(f"Ran throughput test for assessment {assessment['assessment_id']}")

                    if 'packet_loss' in assessment['test_types']:
                        packetloss_results = run_packetloss(assessment['target_ip'])
                        results['packet_loss'] = packetloss_results
                        logging.info(f"Ran packet loss test for assessment {assessment['assessment_id']}")

                    # Store the combined results
                    logging.info(f"Combined results for assessment {assessment['assessment_id']}: {results}")
                    store_results(assessment['assessment_id'], results)
                except Exception as e:
                    logging.error(f"Error processing assessment {assessment['assessment_id']}: {e}")
                    update_assessment_failed(assessment['assessment_id'], str(e))
