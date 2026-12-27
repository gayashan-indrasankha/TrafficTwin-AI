/* Generated from contracts/. Do not edit by hand. */

export type NetworkSpec = {
  schema_version: "1.0";
  label: "synthetic" | "observed";
  network_id: string;
  version: string;
  kind: "six_node" | "osm";
  workspace: "six-node" | "bay-area";
  /**
   * @minItems 1
   */
  edges: [
    {
      id: string;
      geometry: {
        type: "LineString";
        /**
         * @minItems 2
         */
        coordinates: [[unknown, unknown], [unknown, unknown], ...[unknown, unknown][]];
      };
      length_m: number;
      lanes: number;
      speed_kmh: number;
    },
    ...{
      id: string;
      geometry: {
        type: "LineString";
        /**
         * @minItems 2
         */
        coordinates: [[unknown, unknown], [unknown, unknown], ...[unknown, unknown][]];
      };
      length_m: number;
      lanes: number;
      speed_kmh: number;
    }[]
  ];
  /**
   * @minItems 0
   */
  eligible_closures: string[];
  attribution: string;
};
