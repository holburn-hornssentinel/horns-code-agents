/**
 * Horns Scan Store
 * Manages scan execution, progress, and results
 */

import { create } from 'zustand';
import type {
  ScanResponse,
  ScanStatusResponse,
  ScanResultsResponse,
  HistoryScanSummary,
} from '@/lib/agents-api/types';

export interface ScanState {
  // Current scan
  currentScan: ScanResponse | null;
  currentScanStatus: ScanStatusResponse | null;
  currentScanResults: ScanResultsResponse | null;

  // Scan history
  scanHistory: HistoryScanSummary[];
  historyPage: number;
  historyTotal: number;

  // UI state
  isScanning: boolean;
  isFetchingResults: boolean;
  error: string | null;

  // Actions
  setCurrentScan: (scan: ScanResponse | null) => void;
  setCurrentScanStatus: (status: ScanStatusResponse | null) => void;
  setCurrentScanResults: (results: ScanResultsResponse | null) => void;
  setScanHistory: (history: HistoryScanSummary[], total: number, page: number) => void;
  setIsScanning: (isScanning: boolean) => void;
  setIsFetchingResults: (isFetching: boolean) => void;
  setError: (error: string | null) => void;
  reset: () => void;
}

const initialState = {
  currentScan: null,
  currentScanStatus: null,
  currentScanResults: null,
  scanHistory: [],
  historyPage: 1,
  historyTotal: 0,
  isScanning: false,
  isFetchingResults: false,
  error: null,
};

export const useHornsScanStore = create<ScanState>((set) => ({
  ...initialState,

  setCurrentScan: (scan) => set({ currentScan: scan }),

  setCurrentScanStatus: (status) => set({ currentScanStatus: status }),

  setCurrentScanResults: (results) => set({ currentScanResults: results }),

  setScanHistory: (history, total, page) =>
    set({ scanHistory: history, historyTotal: total, historyPage: page }),

  setIsScanning: (isScanning) => set({ isScanning }),

  setIsFetchingResults: (isFetchingResults) => set({ isFetchingResults }),

  setError: (error) => set({ error }),

  reset: () => set(initialState),
}));
