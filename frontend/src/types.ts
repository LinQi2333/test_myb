export type User = {
  id: number;
  username: string;
  email: string;
  date_joined: string;
};

export type GameAccount = {
  id: number;
  nickname: string;
  uid: string;
  server: "cn" | "global";
  note: string;
  record_count: number;
  created_at: string;
  updated_at: string;
};

export type GachaRecord = {
  id: number;
  account: number;
  pool_type: PoolType;
  item_name: string;
  rarity: 3 | 4 | 5;
  pulled_at: string;
  pull_index: number;
  external_id: string;
  created_at: string;
};

export type PoolType =
  | "featured_character"
  | "featured_weapon"
  | "standard_character"
  | "standard_weapon"
  | "beginner"
  | "other";

export type AccountAnalysis = {
  account_id: number;
  total_pulls: number;
  rarity: {
    three_star: number;
    four_star: number;
    five_star: number;
  };
  five_star_rate: number;
  four_star_rate: number;
  average_five_star_pity: number | null;
  pulls_since_last_five: number;
  pity_progress: number;
  soft_pity_reached: boolean;
  luck_score: number;
  luck_label: string;
  pool_counts: Record<string, number>;
  pool_stats: Record<string, { total: number; four_star: number; five_star: number }>;
  recent_five_stars: Array<{
    item_name: string;
    pool_type: PoolType;
    pulled_at: string;
    pull_index: number;
  }>;
};

