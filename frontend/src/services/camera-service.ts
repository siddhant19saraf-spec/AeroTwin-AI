import { apiClient } from "@/lib/api-client";
import type {
  CameraInfo,
  CameraSettings,
  CameraHealth,
  CaptureResult,
  CaptureRequest,
  MediaInfo,
  MediaListResponse,
  MediaMissionFolder,
  StorageUsage,
} from "@/types/camera";

const BASE = "/camera";

export const cameraService = {
  // Camera discovery & status
  async getCameras(): Promise<{ cameras: CameraInfo[]; count: number }> {
    const { data } = await apiClient.get(`${BASE}/cameras`);
    return data;
  },

  async discoverCameras(): Promise<{ discovered: CameraInfo[]; count: number }> {
    const { data } = await apiClient.get(`${BASE}/cameras/discover`);
    return data;
  },

  async getCamera(cameraId = "default"): Promise<CameraInfo> {
    const { data } = await apiClient.get(`${BASE}/cameras/${cameraId}`);
    return data;
  },

  async getCameraHealth(cameraId = "default"): Promise<CameraHealth> {
    const { data } = await apiClient.get(`${BASE}/cameras/${cameraId}/health`);
    return data;
  },

  // Camera settings
  async getCameraSettings(cameraId = "default"): Promise<CameraSettings> {
    const { data } = await apiClient.get(`${BASE}/cameras/${cameraId}/settings`);
    return data;
  },

  async updateCameraSettings(cameraId: string, settings: CameraSettings): Promise<{ success: boolean }> {
    const { data } = await apiClient.put(`${BASE}/cameras/${cameraId}/settings`, settings);
    return data;
  },

  // Storage
  async getStorageUsage(): Promise<StorageUsage> {
    const { data } = await apiClient.get(`${BASE}/storage/usage`);
    return data;
  },

  // Capture
  async capture(req?: CaptureRequest): Promise<CaptureResult> {
    const { data } = await apiClient.post(`${BASE}/capture`, req || { mode: "manual" });
    return data;
  },

  async captureBurst(req?: CaptureRequest): Promise<{ results: CaptureResult[]; count: number }> {
    const { data } = await apiClient.post(`${BASE}/capture/burst`, req || { mode: "burst", burst_count: 5 });
    return data;
  },

  async startAutoCapture(missionId?: string): Promise<{ success: boolean }> {
    const { data } = await apiClient.post(`${BASE}/capture/auto/start`, null, { params: { mission_id: missionId } });
    return data;
  },

  async stopAutoCapture(): Promise<{ success: boolean }> {
    const { data } = await apiClient.post(`${BASE}/capture/auto/stop`);
    return data;
  },

  async captureEmergency(missionId?: string): Promise<CaptureResult> {
    const { data } = await apiClient.post(`${BASE}/capture/emergency`, null, { params: { mission_id: missionId } });
    return data;
  },

  // Recording
  async startRecording(missionId?: string): Promise<{ success: boolean; recording_id: string }> {
    const { data } = await apiClient.post(`${BASE}/recording/start`, null, { params: { mission_id: missionId } });
    return data;
  },

  async stopRecording(recordingId: string): Promise<CaptureResult> {
    const { data } = await apiClient.post(`${BASE}/recording/stop`, null, { params: { recording_id: recordingId } });
    return data;
  },

  // Media management
  async uploadMedia(mediaId: string): Promise<{ success: boolean }> {
    const { data } = await apiClient.post(`${BASE}/media/upload`, null, { params: { media_id: mediaId } });
    return data;
  },

  async getMedia(mediaId: string): Promise<MediaInfo> {
    const { data } = await apiClient.get(`${BASE}/media/${mediaId}`);
    return data;
  },

  async deleteMedia(mediaId: string, permanent = false): Promise<{ success: boolean }> {
    const { data } = await apiClient.delete(`${BASE}/media/${mediaId}`, { params: { permanent } });
    return data;
  },

  async listMedia(filters?: Record<string, unknown>): Promise<MediaListResponse> {
    const { data } = await apiClient.post(`${BASE}/media/list`, filters || {});
    return data;
  },

  async getMediaMetadata(mediaId: string): Promise<MediaInfo> {
    const { data } = await apiClient.get(`${BASE}/media/${mediaId}/metadata`);
    return data;
  },

  async updateMediaMetadata(mediaId: string, metadata: Record<string, unknown>): Promise<MediaInfo> {
    const { data } = await apiClient.put(`${BASE}/media/${mediaId}/metadata`, metadata);
    return data;
  },

  // Mission media
  async getMissionFolders(): Promise<{ folders: MediaMissionFolder[]; count: number }> {
    const { data } = await apiClient.get(`${BASE}/missions/media`);
    return data;
  },

  async getMissionMedia(missionId: string): Promise<{ media: MediaInfo[]; count: number }> {
    const { data } = await apiClient.get(`${BASE}/missions/${missionId}/media`);
    return data;
  },

  getDownloadUrl(mediaId: string): string {
    return `${apiClient.defaults.baseURL}${BASE}/media/${mediaId}/download`;
  },

  getThumbnailUrl(mediaId: string): string {
    return `${apiClient.defaults.baseURL}${BASE}/media/${mediaId}/thumbnail`;
  },
};
