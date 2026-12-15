export type UserRole = 'citizen' | 'officer' | 'admin';

export interface User {
  id: number;
  full_name: string;
  email: string;
  phone?: string;
  role: UserRole;
  is_active: boolean;
  preferences?: Record<string, unknown>;
  created_at: string;
}

export interface DamageDetection {
  id?: number;
  report_id?: number;
  damage_category: string;
  confidence: number;
  bounding_box: {
    x1: number;
    y1: number;
    x2: number;
    y2: number;
    width: number;
    height: number;
  };
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  is_uncertain: boolean;
  frame_index?: number | null;
  track_id?: number | null;
}

export interface RoadReport {
  id: number;
  reporter_id: number;
  reporter_name?: string;
  title: string;
  description?: string;
  road_name?: string;
  latitude?: number | null;
  longitude?: number | null;
  image_path?: string | null;
  annotated_image_path?: string | null;
  video_path?: string | null;
  annotated_video_path?: string | null;
  primary_category?: string | null;
  severity_estimate: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  severity_score: number;
  severity_overridden: boolean;
  damage_status: string;
  uncertainty_flagged: boolean;
  inference_status: string;
  inference_metadata?: Record<string, unknown>;
  feedback_rating?: number | null;
  feedback_comment?: string | null;
  created_at: string;
  updated_at: string;
  detections: DamageDetection[];
}

export interface MaintenanceTask {
  id: number;
  report_id: number;
  assigned_team_id?: string | null;
  assigned_team_name?: string | null;
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  status: string;
  work_description?: string | null;
  assigned_at?: string | null;
  expected_completion?: string | null;
  completed_at?: string | null;
  created_at: string;
  updated_at: string;
  report?: Partial<RoadReport>;
  repair_records?: RepairRecord[];
  status_history?: {
    id: number;
    from_status?: string | null;
    to_status: string;
    notes?: string | null;
    created_at: string;
  }[];
}

export interface RepairRecord {
  id: number;
  maintenance_task_id: number;
  before_image_path?: string | null;
  after_image_path?: string | null;
  inspector_id?: number | null;
  verification_status: string;
  remarks?: string | null;
  created_at: string;
}

export interface ModelExperiment {
  id: number;
  model_label: string;
  experiment_type: string;
  precision: number;
  recall: number;
  f1_score: number;
  map50: number;
  map50_95: number;
  inference_latency: number;
  is_sample_demo: boolean;
  configuration: Record<string, unknown>;
  confusion_matrix?: number[][];
  notes?: string;
  experiment_date: string;
}

export interface NotificationItem {
  id: number;
  user_id: number;
  title: string;
  message: string;
  link?: string | null;
  is_read: boolean;
  created_at: string;
}
