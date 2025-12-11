#!/bin/bash
# Example script to run Code Review workflow

BASE_URL="http://localhost:8000"

echo "Code Review Workflow Example"
echo "============================"

# Check if server is running
if ! curl -s "$BASE_URL/health" > /dev/null; then
    echo "Error: Server is not running. Please start the server first:"
    echo "  uvicorn app.main:app --reload"
    exit 1
fi

# Step 1: Create graph
echo ""
echo "Step 1: Creating graph..."
GRAPH_RESPONSE=$(curl -s -X POST "$BASE_URL/graph/create" \
    -H "Content-Type: application/json" \
    -d @examples/graphs/code_review.json)

GRAPH_ID=$(echo "$GRAPH_RESPONSE" | jq -r '.data.graph_id')
echo "✓ Created graph: $GRAPH_ID"

# Step 2: Run graph with sample code
echo ""
echo "Step 2: Running graph..."
CODE=$(cat examples/sample_code.py | jq -Rs .)
RUN_PAYLOAD=$(jq -n \
    --arg graph_id "$GRAPH_ID" \
    --arg code "$CODE" \
    '{
        "graph_id": $graph_id,
        "initial_state": {
            "code": $code,
            "threshold": 80
        },
        "background": false
    }')

RUN_RESPONSE=$(curl -s -X POST "$BASE_URL/graph/run" \
    -H "Content-Type: application/json" \
    -d "$RUN_PAYLOAD")

RUN_ID=$(echo "$RUN_RESPONSE" | jq -r '.data.run_id')
echo "✓ Started run: $RUN_ID"

# Step 3: Poll for completion
echo ""
echo "Step 3: Polling run state..."
STATUS="running"
while [ "$STATUS" = "running" ] || [ "$STATUS" = "pending" ]; do
    STATE_RESPONSE=$(curl -s "$BASE_URL/graph/state/$RUN_ID")
    STATUS=$(echo "$STATE_RESPONSE" | jq -r '.data.status')
    echo "  Status: $STATUS"
    sleep 1
done

# Step 4: Show final results
echo ""
echo "Final Results:"
echo "=============="
echo "$STATE_RESPONSE" | jq '.data.state | {quality_score, functions: (.functions | length), issues: (.issues | keys | length)}'

