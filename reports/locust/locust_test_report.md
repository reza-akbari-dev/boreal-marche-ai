# Locust Load Testing Report

## Test Environment

- API: FastAPI
- Host: http://127.0.0.1:8010
- Tool: Locust

## Test 1

- Users: 20
- Ramp-up: 2 users/second
- Duration: 1 minute
- Failures: 0%
- RPS: 7.9 requests/second
- Average response time: 86.62 ms
- 95th percentile: 1000 ms

### Observation

The API handled 20 concurrent users with no failures. The overall throughput was about 7.9 requests per second. Most endpoints responded very quickly, generally within a few milliseconds. The overall 95th percentile reached 1000 ms because the `/slow` endpoint intentionally delays each response by one second.

## Test 2

- Users: 50
- Ramp-up: 5 users/second
- Duration: 1 minute
- Failures: 0%
- RPS: 24.1 requests/second
- Average response time: 92.16 ms
- 95th percentile: 1000 ms

## Conclusion

The API handled 50 concurrent users with no failures. The throughput increased to about 24 requests per second. Most endpoints remained fast, with average response times around 7–8 ms. However, the overall 95th percentile reached approximately 1000 ms because the `/slow` endpoint intentionally waits for one second before responding.

## Test 3

- Users: 100
- Ramp-up: 10 users/second
- Duration: 1 minute
- Failures: 0%
- RPS: 47.2 requests/second
- Average response time: 90.42 ms
- 95th percentile: 1000 ms

### Observation

The API handled 100 concurrent users with no failures. Throughput increased to about 47.2 requests per second while the aggregated average response time remained around 90 ms. Most normal endpoints still responded in roughly 7–9 ms on average. The overall 95th percentile remained at about 1000 ms because the `/slow` endpoint intentionally delays each response by one second.

| Metric | 20 Users | 50 Users | 100 Users |
| Failures | 0% | 0% | 0% |
| RPS | 7.9 | 24.1 | 47.2 |
| Avg response | 86.62 ms | 92.16 ms | 90.42 ms |
| 95th percentile | 1000 ms | 1000 ms | 1000 ms |
