#!/bin/bash
# Start TPOT backend and frontend for development

echo "Starting TPOT development servers..."

# Start backend
cd "$(dirname "$0")/../backend"
echo "Starting backend on :8000..."
../.venv/bin/uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!

# Start frontend
cd "$(dirname "$0")/../frontend"
echo "Starting frontend on :5173..."
npx vite --port 5173 &
FRONTEND_PID=$!

# Handle cleanup
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT

echo ""
echo "TPOT is running:"
echo "  Backend:  http://localhost:8000"
echo "  Frontend: http://localhost:5173"
echo "  API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop."
wait
