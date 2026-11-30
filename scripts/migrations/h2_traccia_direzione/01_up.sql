-- Solo colonne nullabili, nessun dato esistente modificato.
ALTER TABLE public.screening_candidates
  ADD COLUMN IF NOT EXISTS h2_price_change   double precision,
  ADD COLUMN IF NOT EXISTS h2_volume_ratio   double precision,
  ADD COLUMN IF NOT EXISTS h2_is_anomaly     boolean,
  ADD COLUMN IF NOT EXISTS h2_reason         text,
  ADD COLUMN IF NOT EXISTS h2_processed_at   timestamptz;
