import type { Stock, Alert, LogEntry, Settings } from './types';

// Same 9 names as market_data_server/algo_engine/config.py STOCK_CONFIG.
// lot verified against Arrow instrument master 2026-12-12; price = 9:20 current-month
// future LTP of the last seeded session (10/11-Dec-2026); lotsHeld is set in Settings.
export const STOCKS: Stock[] = [
  { sym: 'ADANIENSOL', lot: 675, price: 1310.1, sector: 'Power', lotsHeld: 0 },
  { sym: 'ADANIENT', lot: 309, price: 2497.3, sector: 'Energy', lotsHeld: 80 },
  { sym: 'ADANIGREEN', lot: 600, price: 1172.5, sector: 'Renewable Energy', lotsHeld: 0 },
  { sym: 'ADANIPORTS', lot: 475, price: 1886.8, sector: 'Infrastructure', lotsHeld: 435 },
  { sym: 'ADANIPOWER', lot: 3550, price: 188.49, sector: 'Power', lotsHeld: 0 },
  { sym: 'ASTRAL', lot: 425, price: 1226.6, sector: 'Building Materials', lotsHeld: 50 },
  { sym: 'CANBK', lot: 6750, price: 136.88, sector: 'Banking', lotsHeld: 0 },
  { sym: 'HINDALCO', lot: 700, price: 900.95, sector: 'Metals', lotsHeld: 0 },
  { sym: 'JSWSTEEL', lot: 675, price: 1306.3, sector: 'Metals', lotsHeld: 64 },
];

export const EXPIRY_CUR = '28 AUG 2025';
export const EXPIRY_NEXT = '25 SEP 2025';
export const EXPIRY_CUR_DATE = new Date('2025-08-28');
export const EXPIRY_NEXT_DATE = new Date('2025-09-25');
export const RS = String.fromCharCode(8377);

export const DEFAULT_SETTINGS: Settings = {
  tradingDays: 20,
  fyMonths: 12,
  refreshInterval: 10,
  demoLabel: 'yes',
};

export function genAlerts(): Alert[] {
  return [];
}

export function createInitialLogEntries(): LogEntry[] {
  return [];
}
