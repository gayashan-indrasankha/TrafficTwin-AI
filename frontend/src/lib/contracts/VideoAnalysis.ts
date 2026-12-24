/* Generated from contracts/. Do not edit by hand. */

export interface VideoAnalysis {
  schema_version: "1.0";
  label: "ml_estimate" | "observed" | "synthetic";
  analysis_id: string;
  clip_id: string;
  /**
   * @minItems 1
   */
  line_zones: [
    {
      id: string;
      /**
       * @minItems 2
       * @maxItems 2
       */
      start_px: [number, number];
      /**
       * @minItems 2
       * @maxItems 2
       */
      end_px: [number, number];
    },
    ...{
      id: string;
      /**
       * @minItems 2
       * @maxItems 2
       */
      start_px: [number, number];
      /**
       * @minItems 2
       * @maxItems 2
       */
      end_px: [number, number];
    }[]
  ];
  /**
   * @minItems 0
   */
  counts: {
    zone_id: string;
    start_s: number;
    interval_s: number;
    direction: string;
    class: string;
    count: number;
  }[];
  /**
   * Frames per second in the source clip.
   */
  clip_fps: number;
  /**
   * Frames processed per second of elapsed processing time.
   */
  processing_fps: number;
  model_id: string;
  thresholds: {
    [k: string]: number;
  };
  /**
   * Optional whole-number tracker parameters, such as the lost track buffer in frames.
   */
  tracker_settings?: {
    [k: string]: number;
  };
  annotated_video_ref: string;
}
