CREATE TABLE IF NOT EXISTS public.companies
(
    ticker text COLLATE pg_catalog."default" NOT NULL,
    sic numeric,
    sic_description text COLLATE pg_catalog."default",
    CONSTRAINT companies_pkey PRIMARY KEY (ticker)
)

TABLESPACE pg_default;

ALTER TABLE IF EXISTS public.companies
    OWNER to postgres;


CREATE TABLE IF NOT EXISTS public.financials
(
    ticker text COLLATE pg_catalog."default" NOT NULL,
    date date,
    metric_name text COLLATE pg_catalog."default",
    metric_value numeric,
    CONSTRAINT financials_cik_fkey FOREIGN KEY (ticker)
        REFERENCES public.companies (ticker) MATCH SIMPLE
        ON UPDATE NO ACTION
        ON DELETE NO ACTION
)

TABLESPACE pg_default;

ALTER TABLE IF EXISTS public.financials
    OWNER to postgres;