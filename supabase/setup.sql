-- ドパ寿司打「みんなのランキング」用の表。Supabase の SQL Editor に全部貼って Run する。
-- 月ごとの区切りはゲーム側で created_at を見て行う（日本時間の毎月1日0時から数え直す）。

create table if not exists public.scores (
  id         bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  mode       text     not null check (mode in ('norm', 'jou', 'dopa', 'mix')),
  course     smallint not null check (course between 0 and 2),
  name       text     not null check (char_length(name) between 1 and 10 and name !~ '[[:cntrl:]<>]'),
  score      integer  not null check (score between 1 and 150000),
  rank       text     check (char_length(rank) <= 10),
  acc        real     check (acc between 0 and 100)
);
create index if not exists scores_board on public.scores (mode, course, created_at, score desc);

-- 登録の時刻は送られてきた値を使わず、必ずサーバーの今の時刻にする（過去や未来の月に紛れ込ませない）
create or replace function public.scores_force_now() returns trigger language plpgsql as $$
begin
  new.created_at := now();
  return new;
end $$;
drop trigger if exists scores_now on public.scores;
create trigger scores_now before insert on public.scores for each row execute function public.scores_force_now();

-- 誰でも読める・追加できる。書き換えと削除はできない（消すのは管理画面から本人だけ）
alter table public.scores enable row level security;
drop policy if exists "scores_read" on public.scores;
create policy "scores_read" on public.scores for select to anon using (true);
drop policy if exists "scores_add" on public.scores;
create policy "scores_add" on public.scores for insert to anon with check (true);
grant select, insert on public.scores to anon;
