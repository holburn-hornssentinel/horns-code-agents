import { NextRequest } from 'next/server';
import { getExecutionStore } from '@/lib/execution/execution-store';
import { getAnomalyDetector } from '@/lib/anomaly/detector';

/**
 * SSE endpoint for real-time dashboard updates
 * Sends execution lifecycle events and anomaly alerts
 */
export async function GET(request: NextRequest) {
  const encoder = new TextEncoder();

  const stream = new ReadableStream({
    start(controller) {
      const executionStore = getExecutionStore();
      const anomalyDetector = getAnomalyDetector();

      // Send initial state
      const sendInit = () => {
        const summary = executionStore.getSummary();
        const alerts = anomalyDetector.getAlerts(false);

        const data = JSON.stringify({
          type: 'init',
          summary,
          alerts,
          timestamp: Date.now(),
        });

        controller.enqueue(encoder.encode(`data: ${data}\n\n`));
      };

      // Send heartbeat to keep connection alive
      const sendHeartbeat = () => {
        const data = JSON.stringify({
          type: 'heartbeat',
          timestamp: Date.now(),
        });
        controller.enqueue(encoder.encode(`data: ${data}\n\n`));
      };

      // Event handlers
      const onExecutionCreated = (execution: any) => {
        const data = JSON.stringify({
          type: 'execution_created',
          execution,
          timestamp: Date.now(),
        });
        controller.enqueue(encoder.encode(`data: ${data}\n\n`));
      };

      const onExecutionUpdated = (execution: any) => {
        const data = JSON.stringify({
          type: 'execution_updated',
          execution,
          timestamp: Date.now(),
        });
        controller.enqueue(encoder.encode(`data: ${data}\n\n`));
      };

      const onAnomalyDetected = (alert: any) => {
        const data = JSON.stringify({
          type: 'anomaly_detected',
          alert,
          timestamp: Date.now(),
        });
        controller.enqueue(encoder.encode(`data: ${data}\n\n`));
      };

      // Register event listeners
      executionStore.on('execution:created', onExecutionCreated);
      executionStore.on('execution:updated', onExecutionUpdated);
      anomalyDetector.on('anomaly:detected', onAnomalyDetected);

      // Send initial state
      sendInit();

      // Start heartbeat (every 30 seconds)
      const heartbeatInterval = setInterval(() => {
        try {
          sendHeartbeat();
        } catch (error) {
          console.error('[Dashboard Events] Heartbeat error:', error);
          clearInterval(heartbeatInterval);
        }
      }, 30000);

      // Cleanup on connection close
      const cleanup = () => {
        clearInterval(heartbeatInterval);
        executionStore.off('execution:created', onExecutionCreated);
        executionStore.off('execution:updated', onExecutionUpdated);
        anomalyDetector.off('anomaly:detected', onAnomalyDetected);
        console.log('[Dashboard Events] Connection closed, cleaned up listeners');
      };

      // Listen for abort signal
      if (request.signal) {
        request.signal.addEventListener('abort', () => {
          cleanup();
          try {
            controller.close();
          } catch (error) {
            // Controller may already be closed
          }
        });
      }

      // Store cleanup function for manual cleanup if needed
      // @ts-ignore
      controller._cleanup = cleanup;
    },

    cancel() {
      console.log('[Dashboard Events] Stream cancelled');
    },
  });

  return new Response(stream, {
    headers: {
      'Content-Type': 'text/event-stream',
      'Cache-Control': 'no-cache, no-transform',
      Connection: 'keep-alive',
      'X-Accel-Buffering': 'no', // Disable nginx buffering
    },
  });
}
