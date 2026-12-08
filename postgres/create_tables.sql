create table if not exists telegram_users(
    id BIGINT primary key,
    first_name text not null,
    username text,
    last_name text,
    language_code text,
    is_premium bool,
    is_admin bool,
    timestamp timestamp with time zone default current_timestamp
);
create table if not exists coworking(
    id serial primary key,
    status text not null,
    responsible_id BIGINT not null references telegram_users(id),
    duration integer default null,
    created_at timestamp not null default NOW()
);
create table if not exists profiles(
    user_id BIGINT primary key references telegram_users(id) on delete cascade,
    fio text,
    email text,
    educational_group text,
    portfolio_link text,
    majors text [],
    external_links text [],
    skills text [],
    mentor boolean,
    company text
);
create table if not exists subscriptions(
    id BIGINT primary key references telegram_users(id) on delete cascade,
    coworking boolean default false,
    hack_club boolean default false,
    design_club boolean default false,
    gamedev_club boolean default false,
    ai_club boolean default false,
    robot_club boolean default false,
    itam_digest boolean default false
);
create table if not exists clubs(
    id serial primary key,
    name text not null,
    description text not null,
    chat_link text not null,
    created_at timestamp not null default NOW()
);
create table if not exists admin_invite_codes(
    id serial primary key,
    code text,
    rights_ids BIGINT [] not null,
    admin_id BIGINT not null REFERENCES telegram_users(id) on DELETE CASCADE,
    user_id BIGINT REFERENCES telegram_users(id) on DELETE CASCADE,
    created_at TIMESTAMP WITH TIME zone not null default CURRENT_TIMESTAMP,
    activated_at TIMESTAMP WITH TIME zone
);
create table if not exists admin_rights(
    id serial primary key,
    name text not null
);
create table if not exists admin_rights_users(
    id serial primary key,
    user_id BIGINT not null REFERENCES telegram_users(id) on DELETE CASCADE,
    right_id BIGINT not null REFERENCES admin_rights(id) on DELETE CASCADE
);
create table if not exists clubs_additional_links(
    id serial primary key,
    club_id BIGINT not null REFERENCES clubs(id) on DELETE CASCADE,
    link text not null,
    button_name text not null,
    created_at timestamp not null default NOW()
);
create table if not exists activities(
    id serial primary key,
    kind text not null check (kind in ('event', 'course')),
    title text not null,
    description text not null,
    place text not null,
    starts_at timestamp with time zone not null,
    ends_at timestamp with time zone,
    capacity integer,
    created_at timestamp with time zone not null default current_timestamp
);
create table if not exists activity_registrations(
    id serial primary key,
    activity_id BIGINT not null REFERENCES activities(id) on DELETE CASCADE,
    user_id BIGINT not null REFERENCES telegram_users(id) on DELETE CASCADE,
    registered_at timestamp with time zone not null default current_timestamp,
    checked_in_at timestamp with time zone,
    unique (activity_id, user_id)
);
create table if not exists itam_services(
    id serial primary key,
    key_name text not null unique,
    title text not null,
    description text not null,
    link text,
    is_active boolean not null default true,
    sort_order integer not null default 0,
    created_at timestamp with time zone not null default current_timestamp
);

-- Сервисы ITAM, доступные с главного экрана (повторный запуск скрипта их не дублирует)
insert into itam_services (key_name, title, description, link, sort_order) values
    ('mentorship', 'Менторская программа', 'Ментор ITAM поможет разобраться с учебой, проектами и карьерой: разбор задач, код-ревью и советы по развитию. Отметь готовность помогать новичкам в разделе «Профиль», чтобы попасть в программу.', 'https://info.itatmisis.ru/', 10),
    ('internships', 'Стажировки и карьера', 'Подборки стажировок, вакансий и карьерных мероприятий от партнеров ITAM MISIS.', 'https://info.itatmisis.ru/', 20),
    ('coworking', 'Коворкинг ITAM', 'Приходи учиться и работать в коворкинг ITAM. Актуальный статус пространства и ответственного смотри в разделе «Коворкинг».', null, 30),
    ('digest', 'Дайджест ITAM', 'Главные новости и анонсы ITAM: наборы в клубы, мероприятия и полезные материалы.', null, 40)
on conflict (key_name) do nothing;

-- Демо-активности для пустой базы (заполняются только если каталог пуст)
insert into activities (kind, title, description, place, starts_at, ends_at, capacity)
select * from (values
    ('event', 'Открытый митап ITAM', 'Знакомимся с клубами и сервисами ITAM: короткие выступления участников, ответы на вопросы и нетворкинг.', 'Коворкинг ITAM, ауд. Б-315', now() + interval '7 days', now() + interval '7 days' + interval '2 hours', 40),
    ('course', 'Основы Python для новичков', 'Четыре занятия по основам Python: типы данных, функции, работа с файлами и первый проект.', 'Онлайн, Discord ITAM', now() + interval '10 days', now() + interval '10 days' + interval '3 hours', 30),
    ('event', 'Хакатон MISIS Tech', 'Командный хакатон выходного дня: идея, прототип и защита перед экспертами ITAM.', 'Корпус МИСИС, ауд. Г-201', now() + interval '21 days', now() + interval '23 days', 60)
) as seed(kind, title, description, place, starts_at, ends_at, capacity)
where not exists (select 1 from activities);
