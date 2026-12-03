# CSCI4253-FinalProject
Distributed Network Assessment and Exposure Monitor

The goal of this project was to create a distributed network assessment tool that can measure network reachability, connectivity, latency, throughput, and packet loss from different geographical locations. The service was designed to allow users to submit network assessments through a web based user interface by selecting a predefined target address, select what type of assessment and which ports to test depending on the assessment, and select where the test would originate from geographically. 

I designed the system based on a few objectives:
- Central Management: Provide a user a single access point web interface for requesting assessments, viewing the results, and comparing the data collected.
- Distributed testing: Separate the locations of the tests geographically to better assess and compare different network locations.
- Asynchronousity: Separate the assessment request submissions from the actual execution by utilizing a message queue so the central API doesn’t need to perform the tests as well.
- Network measurements: Collect and display measurements for TCP port reachability, TCP connection latency, network throughput, and ICMP packet loss.
- Persistent storage: Keep historical test results, assessment requests, and assessment statuses in a database to be used for comparisons.
- Controlled testing: Restrict the user to testing only approved target IPs for legal purposes.

Software:
- Web Interface: Bootstrap HTML and Javascript
  * Dashboard display, assessment submissions, and result displays
- Webserver and API: Python Flask
  * Handles the HTTP requests, validates assessment requests, manages the assessments, and servers the dashboard pages
- Message Queue: Redis
  * Holds the assessment jobs and distributes work to the correct worker agents
- Persistent Database: PostgreSQL
  * Stores target info, worker agent info, assessment metadata, test types, and results
- Assessment Workers: Python
  * Accept assessment requests and perform network tests
- TCP Connectivity: Python socket library
  * Test if specific TCP ports are reachable
- Latency Testing: Python socket library
  * Measure TCP connection establishment time
- Throughput Testing: iperf3
  * Measure achievable TCP throughput between a worker and target
- Packetloss Testing: ICMP
  * Measure packet loss and ICMP round trip latencies
- Message encoding: JSON
  * Encode assessment requests and worker job information
- Container deployment: Docker & Docker Compose
  * Deploy the PostgreSQL and Redis instances on the central VM
- Service Management: systemd
  * Automatically start or restart the API and workers
- Cloud Infrastructure: Google Cloud Compute Engine
  * Host the central API VM, worker VMs, and target VM
- Operating System: Linux Ubuntu 24.04 LTS
   * Run the API application, database, workers, and network utilities

Overall, the current system is a working prototype for a distributed network assessment platform that contains a single central VM hosting the API, Redis, and database. This central VM introduces a single point of failure that if it were to go down, all new assessment submissions and data collection can be affected. As far as workload capacity, the system has not been fully benchmarked, so the current maximum throughput is currently unknown. Also, with the service hosted on smaller low end Google Cloud instances, the VM resources and network conditions may vary. Even with the limitations, the project successfully produces an API interface that works with message queues, databases, and virtual machines in a distributed service that assesses networks from multiple cloud regions.
