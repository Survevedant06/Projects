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
  max_capacity?: number;
  status: "NORMAL" | "LOW_STOCK" | "OUT_OF_STOCK";
  edge_density?: number;
  fill_percentage?: number;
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
  // New fields from simulation telemetry
  cumulative_entries?: number;
  cumulative_exits?: number;
  revenue_impact_inr?: number;
  oos_loss_per_hr?: number;
  shelf_items_count?: number;
  restock_countdown?: number;
  restock_in_progress?: boolean;
  virtual_baskets?: VirtualBasket[];
  recent_picks?: PickEvent[];
}

export interface VirtualBasketItem {
  id: string;
  name: string;
  brand: string;
  price: string;
  price_num: number;
  icon: string;
}

export interface VirtualBasket {
  shopper_id: number;
  state: string;
  item_count: number;
  total_inr: number;
  items: VirtualBasketItem[];
  last_pick_time: string;
}

export interface PickEvent {
  shopper_id: number;
  brand: string;
  name: string;
  price: string;
  price_num: number;
  icon: string;
  time: string;
}

export interface OccupancyDataPoint {
  time: string;
  occupancy: number;
  queue: number;
}

