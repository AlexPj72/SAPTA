ALTER TABLE public.screening_candidates
  DROP COLUMN IF EXISTS h2_price_change, DROP COLUMN IF EXISTS h2_volume_ratio,
  DROP COLUMN IF EXISTS h2_is_anomaly, DROP COLUMN IF EXISTS h2_reason, DROP COLUMN IF EXISTS h2_processed_at;
