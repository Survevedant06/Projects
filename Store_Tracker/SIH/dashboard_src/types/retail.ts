// SIH 2026 — Edge Retail Intelligence Platform
// TypeScript types for WebSocket telemetry payloads

export interface QueueMember {
  track_id: number;
  wait_time_sec: number;
}

export interface ShelfStatus {
  shelf_id: string;
  shelf_name: string;
  item_count: number;
  min_threshold: number;
  status: "NORMAL" | "LOW_STOCK" | "OUT_OF_STOCK";
  edge_density?: number;
}

export interface CounterStatus {
  counter_id: string;
  name: string;
  queue_count: number;
  wait_time_sec: number;
  status: "OPEN" | "BUSY" | "CRITICAL" | "CLOSED";
  growth_rate?: number;
  predicted_queue_5m?: number;
  predicted_queue_10m?: number;
}

export interface RetailTelemetry {
  event: string;
  timestamp: number;
  iso_timestamp?: string;
  total_store_occupancy: number;
  queue_count: number;
  max_wait_time_sec: number;
  avg_wait_time_sec?: number;
  active_queue_details: QueueMember[];
  shelves: ShelfStatus[];
  counters?: CounterStatus[];
  queue_alert_active?: boolean;
  store_status?: "NORMAL" | "WATCH" | "BUSY" | "CRITICAL";
  fps?: number;
  latency_ms?: number;
  cpu_percent?: number;
  ram_mb?: number;
}

export interface OccupancyDataPoint {
  time: string;
  occupancy: number;
  queue: number;
}
