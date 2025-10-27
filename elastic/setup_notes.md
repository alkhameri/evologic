# EvoLogic - Elasticsearch Setup & Examples

This document covers setting up Elasticsearch Cloud and example queries for the EvoLogic metrics data.

## Setup Steps

1. Create an Elastic Cloud deployment:
   - Go to https://cloud.elastic.co
   - Click "Create deployment"
   - Choose "I/O Optimized" template (smallest size is fine for demo)
   - Note your Cloud ID and generate an API key

2. Update credentials in controller:
   Edit `controller/main.py` and update:
   ```python
   ELASTIC_CLOUD_ID = "your-deployment-id"
   ELASTIC_API_KEY = "your-api-key"
   ```

3. Index will be auto-created on first run with mapping:
   ```json
   {
     "mappings": {
       "properties": {
         "timestamp": {"type": "date"},
         "generation": {"type": "integer"},
          "target_delay": {"type": "float"},
          "duty_cycle": {"type": "float"},
          "measured_delay": {"type": "float"},
          "sample_count": {"type": "integer"},
          "error": {"type": "float"}
       }
     }
   }
   ```

## Example Queries

### REST API Examples

1. Get latest metrics:
```bash
curl -X GET "https://your-deployment.elastic-cloud.com/evologic-metrics/_search" \
  -H "Authorization: ApiKey your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "sort": [{"timestamp": "desc"}],
    "size": 1
  }'
```

2. Find best performing generation (smallest difference between target and measured):
```bash
curl -X GET "https://your-deployment.elastic-cloud.com/evologic-metrics/_search" \
  -H "Authorization: ApiKey your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "size": 1,
    "sort": [
      {
        "_script": {
          "type": "number",
          "script": {
            "source": "Math.abs(doc[\"target_delay\"].value - doc[\"measured_delay\"].value)"
          },
          "order": "asc"
        }
      }
    ]
  }'
```

3. Get average error by generation:
```bash
curl -X GET "https://your-deployment.elastic-cloud.com/evologic-metrics/_search" \
  -H "Authorization: ApiKey your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "size": 0,
    "aggs": {
      "by_generation": {
        "terms": {
          "field": "generation",
          "order": {"avg_error": "asc"}
        },
        "aggs": {
          "avg_error": {
            "avg": {
              "script": {
                "source": "Math.abs(doc[\"target_delay\"].value - doc[\"measured_delay\"].value)"
              }
            }
          }
        }
      }
    }
  }'
```

## Kibana Dashboard

Create a dashboard with these visualizations:

1. Metric: Latest Generation Number
   - Aggregation: Max
   - Field: generation

2. Line Graph: Target vs Measured Delay
   - X-axis: timestamp
   - Y-axis: 
     - target_delay (line)
     - measured_delay (line)
   - Split series: generation (color)

3. Bar Chart: Average Error by Generation
   - X-axis: generation
   - Y-axis: avg(abs(target_delay - measured_delay))

4. Data Table: Latest Results
   - Columns:
     - timestamp
     - generation
     - target_delay
     - measured_delay
     - sample_count
   - Sort: timestamp desc