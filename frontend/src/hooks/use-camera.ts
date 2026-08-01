"use client";

import * as React from "react";

import { cameraService } from "@/services/camera-service";
import type {
  CameraInfo,
  CameraHealth,
  CameraSettings,
  CaptureResult,
  MediaInfo,
  StorageUsage,
  MediaMissionFolder,
  CaptureRequest,
} from "@/types/camera";

interface CameraState {
  camera: CameraInfo | null;
  health: CameraHealth | null;
  settings: CameraSettings | null;
  storage: StorageUsage | null;
  lastCapture: CaptureResult | null;
  captures: CaptureResult[];
  mediaList: MediaInfo[];
  missionFolders: MediaMissionFolder[];
  loading: boolean;
  capturing: boolean;
  autoCapturing: boolean;
  recording: boolean;
  recordingId: string | null;
  error: string | null;
}

export function useCamera(cameraId = "default", pollInterval = 3000) {
  const [state, setState] = React.useState<CameraState>({
    camera: null,
    health: null,
    settings: null,
    storage: null,
    lastCapture: null,
    captures: [],
    mediaList: [],
    missionFolders: [],
    loading: true,
    capturing: false,
    autoCapturing: false,
    recording: false,
    recordingId: null,
    error: null,
  });

  const refresh = React.useCallback(async () => {
    try {
      const [camera, health, settings, storage] = await Promise.all([
        cameraService.getCamera(cameraId).catch(() => null),
        cameraService.getCameraHealth(cameraId).catch(() => null),
        cameraService.getCameraSettings(cameraId).catch(() => null),
        cameraService.getStorageUsage().catch(() => null),
      ]);
      setState((s) => ({
        ...s,
        camera: camera || s.camera,
        health: health || s.health,
        settings: settings || s.settings,
        storage: storage || s.storage,
        loading: false,
        error: null,
      }));
    } catch {
      setState((s) => ({ ...s, loading: false }));
    }
  }, [cameraId]);

  React.useEffect(() => {
    refresh();
    const interval = setInterval(refresh, pollInterval);
    return () => clearInterval(interval);
  }, [refresh, pollInterval]);

  const capture = React.useCallback(async (req?: CaptureRequest) => {
    setState((s) => ({ ...s, capturing: true }));
    try {
      const result = await cameraService.capture(req);
      setState((s) => ({
        ...s,
        lastCapture: result,
        captures: [...s.captures.slice(-50), result],
        capturing: false,
        error: result.error || null,
      }));
      return result;
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Capture failed";
      setState((s) => ({ ...s, capturing: false, error: msg }));
      return { success: false, media_id: null, media: null, error: msg } as CaptureResult;
    }
  }, []);

  const captureBurst = React.useCallback(async (count = 5) => {
    setState((s) => ({ ...s, capturing: true }));
    try {
      const result = await cameraService.captureBurst({ mode: "burst", burst_count: count });
      setState((s) => ({
        ...s,
        lastCapture: result.results[result.results.length - 1] || null,
        captures: [...s.captures.slice(-50), ...result.results],
        capturing: false,
      }));
      return result;
    } catch {
      setState((s) => ({ ...s, capturing: false }));
      return { results: [], count: 0 };
    }
  }, []);

  const startAutoCapture = React.useCallback(async (missionId?: string) => {
    const result = await cameraService.startAutoCapture(missionId);
    if (result.success) {
      setState((s) => ({ ...s, autoCapturing: true }));
    }
    return result;
  }, []);

  const stopAutoCapture = React.useCallback(async () => {
    const result = await cameraService.stopAutoCapture();
    if (result.success) {
      setState((s) => ({ ...s, autoCapturing: false }));
    }
    return result;
  }, []);

  const startRecording = React.useCallback(async (missionId?: string) => {
    const result = await cameraService.startRecording(missionId);
    if (result.success) {
      setState((s) => ({ ...s, recording: true, recordingId: result.recording_id }));
    }
    return result;
  }, []);

  const stopRecording = React.useCallback(async () => {
    if (!state.recordingId) return { success: false, media_id: null, media: null, error: "Not recording" } as CaptureResult;
    const result = await cameraService.stopRecording(state.recordingId);
    if (result.success) {
      setState((s) => ({
        ...s,
        recording: false,
        recordingId: null,
        lastCapture: result,
        captures: [...s.captures.slice(-50), result],
      }));
    }
    return result;
  }, [state.recordingId]);

  const captureEmergency = React.useCallback(async (missionId?: string) => {
    const result = await cameraService.captureEmergency(missionId);
    if (result.success) {
      setState((s) => ({ ...s, lastCapture: result, captures: [...s.captures.slice(-50), result] }));
    }
    return result;
  }, []);

  const updateSettings = React.useCallback(async (settings: CameraSettings) => {
    const result = await cameraService.updateCameraSettings(cameraId, settings);
    if (result.success) {
      setState((s) => ({ ...s, settings }));
    }
    return result;
  }, [cameraId]);

  const refreshMedia = React.useCallback(async (missionId?: string) => {
    try {
      if (missionId) {
        const result = await cameraService.getMissionMedia(missionId);
        setState((s) => ({ ...s, mediaList: result.media }));
      } else {
        const result = await cameraService.listMedia({ page_size: 100 });
        setState((s) => ({ ...s, mediaList: result.items }));
      }
    } catch { /* ignore */ }
  }, []);

  const refreshMissionFolders = React.useCallback(async () => {
    try {
      const result = await cameraService.getMissionFolders();
      setState((s) => ({ ...s, missionFolders: result.folders }));
    } catch { /* ignore */ }
  }, []);

  return {
    ...state,
    refresh,
    capture,
    captureBurst,
    startAutoCapture,
    stopAutoCapture,
    startRecording,
    stopRecording,
    captureEmergency,
    updateSettings,
    refreshMedia,
    refreshMissionFolders,
  };
}
