import streamlit as st
import pandas as pd
import plotly.express as px
from decimal import Decimal
from uuid import uuid4
from core import Finance, Store, commitment
from chain import Chain
st.set_page_config(page_title='AFL | Finance Ledger', page_icon='◈', layout='wide')
st.markdown('''<style>
[data-testid="stAppViewContainer"], [data-testid="stMain"] {background:#f4f6fa;}
[data-testid="stHeader"] {background:transparent;}
[data-testid="stMainBlockContainer"], .main .block-container {max-width: none !important; width:100%; padding: 3.5rem 2.5rem 3rem !important;}
[data-testid="stSidebar"] {background:#172333 !important; border-right:1px solid #263549;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"], [data-testid="stSidebar"] [data-testid="stVerticalBlock"], [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] {background:transparent !important;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p, [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {color:#b9c8da !important;}
[data-testid="stSidebar"] button[kind="secondary"] {background:transparent !important;color:#dce6f3 !important;border:1px solid transparent !important;justify-content:flex-start;box-shadow:none;}
[data-testid="stSidebar"] button[kind="secondary"]:hover {background:#29394e !important;border-color:#43546a !important;}
[data-testid="stSidebar"] button[kind="primary"] {background:#30445e !important;color:#fff !important;border:1px solid #465d79 !important;justify-content:flex-start;}
[data-testid="stSidebar"] hr {border-color:#344357;}
[data-testid="stMetric"] {background:#fff;border:1px solid #dfe5ee;border-radius:12px;padding:20px;min-height:116px;}
[data-testid="stMetricValue"] {font-size:clamp(1.1rem,2vw,1.8rem);font-weight:650;letter-spacing:-.04em;}
[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"]:has(> div[style*="border"]) {border-radius:12px;}
[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"] > div[style*="border"] {background:#fff;border-radius:12px;}
h1 {font-size:2.2rem !important;letter-spacing:-.045em;} h2 {font-size:1.45rem !important;letter-spacing:-.025em;} h3 {font-size:1.15rem !important;}
.stButton button,.stDownloadButton button,.stFormSubmitButton button {border-radius:8px;font-weight:600;min-height:42px;}
[data-testid="stDataFrame"] {border-radius:10px;overflow:hidden;}
.afl-brand {font-size:30px;font-weight:750;color:#fff !important;letter-spacing:-1px;margin:12px 0 0;}.afl-brand span {color:#f06469;}.afl-sub {font-size:11px;color:#b9c8da !important;margin-bottom:24px;letter-spacing:1.6px;}
@media(max-width:800px){[data-testid="stMainBlockContainer"],.main .block-container{padding:3.5rem 1rem 2rem !important;}}
</style>''', unsafe_allow_html=True)
S = st.session_state
NAV_LABELS = {'Overview': 'Обзор', 'Transactions': 'Операции', 'Integrity Audit': 'Аудит целостности', 'Integrity Lab': 'Лаборатория целостности', 'Blockchain': 'Блокчейн', 'Vault': 'Хранилище AVAX'}
if S.get('_ui_locale') != 'ru':
    S.pop('audit', None)
    S['_ui_locale'] = 'ru'
TYPE_LABELS = {'income': 'Доход', 'expense': 'Расход'}
CATS = ['food', 'transport', 'shopping', 'utilities', 'entertainment', 'health', 'salary', 'other']
LABELS = {'food': 'Продукты и питание', 'transport': 'Транспорт', 'shopping': 'Покупки', 'utilities': 'ЖКХ', 'entertainment': 'Развлечения', 'health': 'Здоровье', 'salary': 'Зарплата', 'other': 'Прочее'}
STATUS = {'LOCAL_ONLY': 'Локальный черновик', 'REGISTERED': 'Зарегистрировано', 'PENDING': 'Ожидает подтверждения', 'FAILED': 'Ошибка', 'UNKNOWN': 'Неизвестно'}

# Форматирование суммы из минимальных денежных единиц.
def money(n, currency):
    return f'{Decimal(n) / 100:,.2f} {currency}'

# Сокращённое отображение адресов и идентификаторов.
def short(s):
    return str(s)[:10] + '…' + str(s)[-6:]

# Сохранение уведомления перед повторным запуском Streamlit.
def flash(message, kind='success'):
    S['notice'] = (kind, message)
    st.rerun()

# Отображение ошибки без раскрытия технических секретов.
def error(e):
    st.error(f'Ошибка операции ({type(e).__name__}). Проверьте сеть, баланс и настройки контракта.')

# Заголовок и описание раздела.
def heading(title, subtitle):
    st.title(title)
    st.caption(subtitle)
# ==================== Боковое меню ====================
with st.sidebar:
    st.markdown('<div class="afl-brand"><span>◈</span> AFL.</div><div class="afl-sub">ФИНАНСОВЫЙ РЕЕСТР</div>', unsafe_allow_html=True)
    ch = S.get('chain')
    c = S.get('contract')
    if 'nav' not in S:
        S['nav'] = 'Blockchain' if not ch or not c else 'Overview'
    if not ch or not c:
        S['nav'] = 'Blockchain'
    for name, icon in [('Overview', ':material/dashboard:'), ('Transactions', ':material/receipt_long:'), ('Integrity Audit', ':material/verified_user:'), ('Integrity Lab', ':material/science:'), ('Vault', ':material/account_balance_wallet:'), ('Blockchain', ':material/hub:')]:
        if st.button(NAV_LABELS[name], icon=icon, key='nav_' + name, type='primary' if S['nav'] == name else 'secondary', use_container_width=True, disabled=name != 'Blockchain' and (not (ch and c))):
            S['nav'] = name
            st.rerun()
    page = S['nav']
    st.divider()
    ch = S.get('chain')
    c = S.get('contract')
    st.caption('СТАТУС СЕТИ')
    st.markdown('**' + (ch.mode + ' · Подключено' if ch else 'Нет подключения') + '**')
    if ch:
        st.caption(short(ch.owner))
    st.caption('Контракт ' + (short(c.address) if c else 'не подключён'))
    st.divider()
    st.caption('AFL / Гибридный реестр · v4 UI')
if 'notice' in S:
    kind, msg = S.pop('notice')
    getattr(st, kind)(msg)
if page == 'Blockchain' or not ch or (not c):
    heading(NAV_LABELS['Blockchain'], 'Управление сетью, кошельком и смарт-контрактом.')
    # ==================== Подключение к блокчейну ====================
    if page != 'Blockchain':
        st.info('Подключитесь к сети и разверните или подключите контракт.')
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.subheader('01 / Подключение к сети')
            mode = st.radio('Среда', ['LOCAL', 'FUJI'], format_func=lambda x: 'Локальная EVM' if x == 'LOCAL' else 'Fuji', index=1 if ch and ch.mode == 'FUJI' else 0, horizontal=True)
            st.caption('Локальная EVM временная. Fuji — публичная тестовая сеть с тестовыми AVAX.')
            st.caption('Шаг 1 из 2 · Подключите кошелёк')
            if st.button('Подключиться к сети', type='primary', use_container_width=True):
                try:
                    with st.spinner('Подключение…'):
                        new = Chain(mode)
                    S['chain'] = new
                    S.pop('contract', None)
                    flash('Сеть подключена.')
                except Exception as e:
                    error(e)
            if ch:
                st.caption('Активный кошелёк')
                st.code(ch.owner, language=None)
                try:
                    st.metric('Баланс кошелька', f"{ch.w.from_wei(ch.w.eth.get_balance(ch.owner), 'ether'):.6f} " + ('AVAX' if ch.mode == 'FUJI' else 'ETH (локально)'))
                    st.caption(f'Chain ID {ch.w.eth.chain_id} · Блок {ch.w.eth.block_number:,}')
                except Exception as e:
                    error(e)
    with right:
        with st.container(border=True):
            st.subheader('02 / Смарт-контракт')
            st.caption('Шаг 2 из 2 · Подключите существующий контракт или разверните новый.')
            address = st.text_input('Адрес существующего контракта', value=c.address if c else '', placeholder='0x…', key='attach_address_' + (ch.mode if ch else 'none'))
            if st.button('Подключить контракт', disabled=not ch or not address, use_container_width=True):
                try:
                    candidate = ch.attach(address.strip())
                    candidate.functions.getTransactionCount().call()
                    S['contract'] = candidate
                    flash('Контракт подключён.')
                except Exception as e:
                    error(e)
            confirm = st.checkbox('Я подтверждаю отправку транзакции развёртывания')
            if st.button('Развернуть новый контракт', disabled=not ch or not confirm, type='primary', use_container_width=True):
                try:
                    with st.spinner('Развёртывание контракта…'):
                        candidate, receipt = ch.deploy()
                    S['contract'] = candidate
                    S['last_receipt'] = dict(receipt)
                    flash('Контракт успешно развёрнут.')
                except Exception as e:
                    error(e)
            if c:
                st.caption('Активный контракт')
                st.code(c.address, language=None)
                if ch.mode == 'FUJI':
                    st.markdown(f'[Посмотреть контракт в Explorer](https://build.avax.network/explorer/fuji/c-chain/address/{c.address})')
    if ch and c:
        st.success('Всё готово. Контракт подключён.')
        if st.button('Открыть обзор', type='primary', icon=':material/arrow_forward:'):
            S['nav'] = 'Overview'
            st.rerun()
    if not (ch and c):
        st.divider()
        st.subheader('Рабочее пространство')
        for col, title, detail in zip(st.columns(3), ['Финансовый обзор', 'Реестр операций', 'Аудит целостности'], ['Баланс и движение средств по валютам.', 'Создание записей и публикация криптографических хешей.', 'Сверка локальных записей со смарт-контрактом.']):
            with col:
                with st.container(border=True):
                    st.markdown('**' + title + '**')
                    st.caption(detail)
        st.caption('Разделы доступны после подключения контракта. Демонстрационные данные не используются.')
    st.stop()
db = Store()
scope = ch.scope(c)
rows = db.rows(scope)
records = {r['id']: r for r in rows}
data = {r['id']: Finance.model_validate_json(r['payload']) for r in rows}

# Подпись финансовой записи для элементов выбора.
def label(i):
    d = data[i]
    return f'{d.description or LABELS.get(d.category, d.category)} · {money(d.amount_minor, d.currency)} · {i[:8]}'

# Подготовка финансовых записей для таблицы.
def table(items):
    return pd.DataFrame([{'Дата (UTC)': d.transaction_date.strftime('%Y-%m-%d %H:%M'), 'Описание': d.description or '—', 'Категория': LABELS.get(d.category, d.category), 'Тип': TYPE_LABELS.get(d.type, d.type), 'Сумма': money(d.amount_minor, d.currency), 'Статус': STATUS.get(r['status'], r['status']), 'ID': r['id']} for r in items for d in [data[r['id']]]])

# Отправка операции и обновление локальных статусов по квитанции.
def submit(fn, items):
    for r in items:
        db.state(r['id'], 'PENDING')

    # Сохранение хеша отправляемой транзакции.
    def saved(h):
        for r in items:
            db.state(r['id'], 'PENDING', h)
    try:
        with st.spinner('Ожидание подтверждения транзакции…'):
            receipt = ch.send(fn, saved)
        for r in items:
            db.state(r['id'], 'REGISTERED' if receipt.status else 'FAILED', block=receipt.blockNumber)
        S['last_receipt'] = dict(receipt)
        flash('Транзакция подтверждена.' if receipt.status else 'Транзакция отклонена.', 'success' if receipt.status else 'error')
    except Exception as e:
        for r in items:
            db.state(r['id'], 'UNKNOWN')
        flash(f'Подтверждение недоступно ({type(e).__name__}). Сверьте квитанцию перед повторной отправкой.', 'warning')

# Пересчёт локального хеша и сверка с контрактом.
def verify(r, d=None):
    d = d or data[r['id']]
    return c.functions.verifyTransaction(bytes.fromhex(r['chain_key']), commitment(d, bytes.fromhex(r['salt']))).call()

# Отображение последней квитанции блокчейна.
def receipt_panel():
    if S.get('last_receipt'):
        r = S['last_receipt']
        with st.expander('Последняя квитанция блокчейна'):
            a, b = st.columns(2)
            a.metric('Расход газа (Gas)', f"{r['gasUsed']:,}")
            b.metric('Блок', str(r['blockNumber']))
            h = r['transactionHash'].hex()
            h = '0x' + h.removeprefix('0x')
            st.code(h, language=None)
            if ch.mode == 'FUJI':
                st.markdown(f'[Открыть транзакцию в Explorer](https://build.avax.network/explorer/fuji/c-chain/tx/{h})')
# ==================== Финансовый обзор ====================
if page == 'Overview':
    heading(NAV_LABELS['Overview'], 'Финансовые операции и баланс, проверенный по блокчейну.')
    currency = st.selectbox('Валюта отчёта', ['RUB', 'USD', 'EUR'])
    selected = [r for r in rows if data[r['id']].currency == currency]
    verified = []
    failures = 0
    with st.spinner('Проверка целостности реестра…'):
        for r in selected:
            try:
                match, active = verify(r)
                if match and active:
                    verified.append(data[r['id']])
            except Exception:
                failures += 1
    inc = sum((d.amount_minor for d in verified if d.type == 'income'))
    out = sum((d.amount_minor for d in verified if d.type == 'expense'))
    if failures:
        st.warning(f'Недоступных проверок: {failures}. Итоги неполные.')
    a, b, d, e = st.columns(4)
    a.metric('Проверенный баланс', money(inc - out, currency))
    b.metric('Доходы', money(inc, currency))
    d.metric('Расходы', money(out, currency))
    e.metric('Активные проверенные', f'{len(verified)} / {len(selected)}')
    st.caption('В итогах учитываются только активные записи с совпадающими хешами. Валюты не суммируются.')
    l, r = st.columns([3, 2])
    with l:
        with st.container(border=True):
            st.subheader('Движение средств')
            if verified:
                df = pd.DataFrame([{'День': x.transaction_date.date(), 'Тип': TYPE_LABELS.get(x.type, x.type), 'Сумма': x.amount_minor / 100} for x in verified])
                df = df.groupby(['День', 'Тип'], as_index=False)['Сумма'].sum()
                fig = px.bar(df, x='День', y='Сумма', color='Тип', barmode='group', color_discrete_map={'Доход': '#168477', 'Расход': '#D85B63'})
                fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), legend_title_text='', xaxis_title=None, yaxis_title=currency)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info('Зарегистрируйте первую операцию для отображения движения средств.')
    with r:
        with st.container(border=True):
            st.subheader('Расходы по категориям')
            exp = [{'Категория': LABELS.get(x.category, x.category), 'Сумма': x.amount_minor / 100} for x in verified if x.type == 'expense']
            if exp:
                df = pd.DataFrame(exp).groupby('Категория', as_index=False)['Сумма'].sum()
                fig = px.pie(df, names='Категория', values='Сумма', hole=0.72, color_discrete_sequence=['#D85B63', '#344D70', '#168477', '#D5A64C', '#8295B1', '#A98CC5'])
                fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation='h'))
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info('Нет проверенных расходов в этой валюте.')
    st.subheader('Последние операции')
    if selected:
        st.dataframe(table(sorted(selected, key=lambda r: data[r['id']].transaction_date, reverse=True)[:10]), hide_index=True, use_container_width=True)
    else:
        st.info('Операций пока нет. Создайте запись в разделе «Операции».')
    receipt_panel()
# ==================== Управление операциями ====================
elif page == 'Transactions':
    heading(NAV_LABELS['Transactions'], 'Создание, регистрация и управление финансовыми операциями.')
    browse, create, register, manage = st.tabs(['Все операции', 'Новая операция', 'Регистрация в блокчейне', 'Управление записью'])
    with browse:
        a, b, d = st.columns([2, 1, 1])
        q = a.text_input('Поиск', placeholder='Описание, контрагент, ID…')
        status = b.selectbox('Статус', ['All'] + list(STATUS), format_func=lambda x: 'Все' if x == 'All' else STATUS.get(x, x))
        currency = d.selectbox('Валюта', ['All', 'RUB', 'USD', 'EUR'], format_func=lambda x: 'Все' if x == 'All' else x)
        filtered = [r for r in rows if (status == 'All' or r['status'] == status) and (currency == 'All' or data[r['id']].currency == currency) and (q.casefold() in (r['id'] + ' ' + data[r['id']].description + ' ' + (data[r['id']].merchant or '') + ' ' + data[r['id']].category).casefold())]
        st.caption(f'Количество записей: {len(filtered)}')
        if filtered:
            df = table(sorted(filtered, key=lambda r: data[r['id']].transaction_date, reverse=True))
            st.dataframe(df, hide_index=True, use_container_width=True)
            st.download_button('Экспорт выбранных записей в CSV', df.to_csv(index=False).encode('utf-8-sig'), 'transactions.csv', 'text/csv')
        else:
            st.info('Записи не найдены.')
    with create:
        with st.form('create', clear_on_submit=True):
            a, b = st.columns(2)
            kind = a.radio('Тип операции', ['expense', 'income'], horizontal=True, format_func=lambda x: TYPE_LABELS[x])
            currency = b.selectbox('Валюта', ['RUB', 'USD', 'EUR'])
            amount = a.number_input('Сумма (в денежных единицах)', min_value=0.01, max_value=10000000000000.0, value=100.0, step=0.01, format='%.2f')
            category = b.selectbox('Категория', CATS, format_func=lambda x: LABELS[x])
            desc = st.text_input('Описание')
            merchant = st.text_input('Контрагент')
            save = st.form_submit_button('Сохранить операцию', type='primary')
        if save:
            try:
                d = Finance(type=kind, amount_minor=int((Decimal(str(amount)) * 100).quantize(Decimal('1'))), currency=currency, category=category, description=desc, merchant=merchant or None)
                _, key = ch.ids(str(d.transaction_id))
                db.add(d, scope, key)
                flash('Операция сохранена локально.')
            except Exception as e:
                error(e)
    with register:
        eligible = [r['id'] for r in rows if r['status'] == 'LOCAL_ONLY' and (not r['previous'])]
        st.metric('Готово к регистрации', len(eligible))
        st.caption('Публикуются только криптографические хеши. Финансовые данные остаются в SQLite. До 50 записей за раз.')
        chosen = st.multiselect('Выберите записи', eligible, format_func=label, max_selections=50)
        if st.button('Зарегистрировать выбранные', type='primary', disabled=not chosen):
            items = [records[i] for i in chosen]
            submit(c.functions.registerBatch([ch.ids(i)[0] for i in chosen], [bytes.fromhex(r['digest']) for r in items]), items)
    with manage:
        if not rows:
            st.info('Сначала создайте операцию.')
        else:
            i = st.selectbox('Операция', list(records), format_func=label)
            r = records[i]
            d = data[i]
            key = bytes.fromhex(r['chain_key'])
            st.metric('Сумма', money(d.amount_minor, d.currency))
            st.caption(STATUS.get(r['status'], r['status']))
            with st.expander('Технические сведения'):
                st.json({k: v for k, v in r.items() if k not in ('salt', 'payload')})
                st.json(d.model_dump(mode='json'))
            if r['tx'] and st.button('Сверить квитанцию'):
                try:
                    rec = ch.w.eth.get_transaction_receipt('0x' + r['tx'].removeprefix('0x'))
                    db.state(i, 'REGISTERED' if rec.status else 'FAILED', block=rec.blockNumber)
                    flash('Квитанция сверена.')
                except Exception:
                    st.warning('Квитанция недоступна. Проверьте транзакцию перед повторной отправкой.')
            if st.button('Загрузить состояние из блокчейна', key='load_' + i):
                try:
                    S['record_state'] = (scope, i, c.functions.getTransaction(key).call() if c.functions.isRegistered(key).call() else None)
                except Exception as e:
                    error(e)
            state = S.get('record_state')
            on = state[2] if state and state[:2] == (scope, i) else None
            if on:
                st.write('Статус в блокчейне: ' + {0: 'Активна', 1: 'Аннулирована', 2: 'Заменена'}.get(int(on[3]), 'Неизвестно'))
                if int(on[3]) == 0:
                    a, b = st.columns(2)
                    with a:
                        new = st.number_input('Исправленная сумма', min_value=0.01, max_value=10000000000000.0, value=float(Decimal(d.amount_minor) / 100), format='%.2f', key='correct_' + i)
                        if st.button('Зарегистрировать исправление', type='primary'):
                            try:
                                updated = d.model_copy(update={'transaction_id': uuid4(), 'amount_minor': int((Decimal(str(new)) * 100).quantize(Decimal('1')))})
                                raw, k = ch.ids(str(updated.transaction_id))
                                nid = db.add(updated, scope, k, i)
                                nr = next((x for x in db.rows(scope) if x['id'] == nid))
                                S.pop('record_state', None)
                                submit(c.functions.correctTransaction(key, raw, bytes.fromhex(nr['digest'])), [nr])
                            except Exception as e:
                                error(e)
                    with b:
                        confirm = st.checkbox('Подтверждаю окончательное аннулирование', key='revoke_' + i)
                        if st.button('Аннулировать операцию', disabled=not confirm):
                            try:
                                with st.spinner('Аннулирование…'):
                                    rec = ch.send(c.functions.revokeTransaction(key))
                                S['last_receipt'] = dict(rec)
                                S.pop('record_state', None)
                                flash('Запись аннулирована.' if rec.status else 'Аннулирование отклонено.', 'success' if rec.status else 'error')
                            except Exception as e:
                                error(e)
            elif state and state[:2] == (scope, i):
                st.info('Запись не зарегистрирована в блокчейне.')
    receipt_panel()
# ==================== Аудит целостности ====================
elif page == 'Integrity Audit':
    heading('Аудит целостности', 'Сравнение локальных криптографических хешей с данными смарт-контракта.')
    if st.button('Запустить аудит целостности', type='primary', disabled=not rows):
        result = []
        progress = st.progress(0)
        for j, r in enumerate(rows):
            try:
                exists = c.functions.isRegistered(bytes.fromhex(r['chain_key'])).call()
                match, active = verify(r)
                outcome = 'Не зарегистрирована' if not exists else 'Несовпадение' if not match else 'Проверена, активна' if active else 'Проверена, неактивна'
            except Exception:
                outcome = 'Недоступно'
            result.append({'Операция': label(r['id']), 'ID': r['id'], 'Результат': outcome})
            progress.progress((j + 1) / len(rows))
        progress.empty()
        S['audit'] = (scope, result)
    audit = S.get('audit')
    if audit and audit[0] == scope:
        df = pd.DataFrame(audit[1])
        st.caption('Результаты последнего аудита. Повторите проверку после изменений.')
        a, b, d, e = st.columns(4)
        a.metric('Проверено', len(df))
        b.metric('Проверена, активна', int((df['Результат'] == 'Проверена, активна').sum()))
        d.metric('Несовпадение', int((df['Результат'] == 'Несовпадение').sum()))
        e.metric('Недоступно', int((df['Результат'] == 'Недоступно').sum()))
        st.dataframe(df, hide_index=True, use_container_width=True)
        st.download_button('Экспорт аудита в CSV', df.to_csv(index=False).encode('utf-8-sig'), 'audit.csv', 'text/csv')
    else:
        st.info('Запустите аудит реестра. Транзакция в блокчейн не отправляется.')
# ==================== Лаборатория целостности ====================
elif page == 'Integrity Lab':
    heading('Лаборатория целостности', 'Демонстрация влияния изменения данных на зарегистрированный хеш.')
    if not rows:
        st.info('Сначала создайте и зарегистрируйте операцию.')
    else:
        i = st.selectbox('Запись для проверки', list(records), format_func=label)
        r = records[i]
        d = data[i]
        delta = st.number_input('Увеличить сумму на (копейки или центы)', min_value=1, value=1, step=1, max_value=1000000)
        changed = d.model_copy(update={'amount_minor': d.amount_minor + delta})
        salt = bytes.fromhex(r['salt'])
        a, b = st.columns(2)
        with a:
            with st.container(border=True):
                st.subheader('Исходная запись')
                st.metric('Сумма', money(d.amount_minor, d.currency))
                st.caption('Хеш SHA-256')
                st.code(commitment(d, salt).hex(), language=None)
        with b:
            with st.container(border=True):
                st.subheader('Имитация изменения')
                st.metric('Сумма', money(changed.amount_minor, d.currency))
                st.caption('Хеш SHA-256')
                st.code(commitment(changed, salt).hex(), language=None)
        if st.button('Проверить оба хеша', type='primary'):
            try:
                if not c.functions.isRegistered(bytes.fromhex(r['chain_key'])).call():
                    st.warning('Зарегистрируйте запись перед экспериментом.')
                else:
                    original, active = verify(r)
                    altered, _ = verify(r, changed)
                    a, b = st.columns(2)
                    a.metric('Исходный хеш', 'СОВПАДАЕТ' if original else 'НЕ СОВПАДАЕТ')
                    b.metric('Изменённый хеш', 'СОВПАДАЕТ' if altered else 'НЕ СОВПАДАЕТ')
                    st.caption('Запись в блокчейне: ' + ('активна' if active else 'неактивна'))
                    if original and (not altered):
                        st.success('Изменение обнаружено. Исходный хеш совпадает с хешем в блокчейне.')
                    else:
                        st.warning('Условия демонстрации не выполнены.')
            except Exception as e:
                error(e)
        st.caption('Только симуляция. Локальные данные не изменяются, транзакция не отправляется.')
# ==================== Хранилище AVAX ====================
elif page == 'Vault':
    unit = 'AVAX' if ch.mode == 'FUJI' else 'ETH'
    heading('Хранилище ' + unit, 'Внесение и вывод тестовых средств через смарт-контракт.')
    st.caption('Средства хранилища не входят в баланс финансового реестра. За каждую отправку взимается Gas.')
    try:
        own = c.functions.getDepositBalance(ch.owner).call()
        total = c.functions.getContractBalance().call()
        wallet = ch.w.eth.get_balance(ch.owner)
    except Exception:
        st.warning('Хранилище недоступно. Для этой функции требуется новый контракт V4. Старый реестр можно продолжать использовать без хранилища.')
        st.stop()

    # Преобразование wei в единицы нативной валюты.
    def display_amount(value):
        return f"{ch.w.from_wei(value, 'ether'):f} {unit}"
    a, b, d = st.columns(3)
    a.metric('Баланс кошелька', display_amount(wallet))
    b.metric('Ваш вклад', display_amount(own))
    d.metric('Баланс контракта', display_amount(total))
    left, right = st.columns(2)
    for col, deposit in [(left, True), (right, False)]:
        action = 'Пополнение' if deposit else 'Вывод'
        with col:
            with st.container(border=True):
                st.subheader(action)
                with st.form('vault_' + action):
                    amount = st.text_input('Сумма, ' + unit, value='0.01')
                    confirm = st.checkbox('Подтверждаю отправку транзакции')
                    clicked = st.form_submit_button('Внести средства' if deposit else 'Вывести средства', type='primary', use_container_width=True)
                if clicked:
                    try:
                        if S.get('vault_pending', (None,))[0] == scope:
                            raise ValueError('Сначала проверьте предыдущую транзакцию.')
                        if not confirm:
                            raise ValueError('Подтвердите отправку.')
                        import re
                        if not re.fullmatch('[0-9]{1,30}(?:[.,][0-9]{1,18})?', amount.strip()):
                            raise ValueError('Введите положительную сумму, до 18 знаков после запятой.')
                        whole, _, fraction = amount.strip().replace(',', '.').partition('.')
                        value = int(whole) * 10 ** 18 + int(fraction.ljust(18, '0') or '0')
                        if value <= 0 or value > (wallet if deposit else own):
                            raise ValueError('Недостаточно средств или неверная сумма.')
                        fn = c.functions.deposit() if deposit else c.functions.withdraw(value)

                        # Сохранение хеша операции хранилища до подтверждения.
                        def remember(h):
                            S['vault_pending'] = (scope, h)
                        with st.spinner('Ожидание подтверждения…'):
                            rec = ch.send(fn, remember, value=value if deposit else 0)
                        S.pop('vault_pending', None)
                        S['last_receipt'] = dict(rec)
                        flash('Операция подтверждена.' if rec.status else 'Операция отклонена.', 'success' if rec.status else 'error')
                    except ValueError as e:
                        st.error(str(e))
                    except Exception as e:
                        error(e)
    pending = S.get('vault_pending')
    if pending and pending[0] == scope:
        st.warning('Результат предыдущей отправки неизвестен. Проверьте транзакцию перед повторной отправкой.')
        st.code(pending[1], language=None)
        if st.button('Проверить квитанцию хранилища'):
            try:
                rec = ch.w.eth.get_transaction_receipt(pending[1])
                S['last_receipt'] = dict(rec)
                S.pop('vault_pending', None)
                flash('Операция подтверждена.' if rec.status else 'Операция отклонена.', 'success' if rec.status else 'error')
            except Exception:
                st.info('Квитанция пока недоступна.')
    receipt_panel()
