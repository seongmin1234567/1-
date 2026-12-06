import datetime
import io
import json
import re

import altair as alt
import pandas as pd
import requests
import streamlit as st

# ==============================================================================
# 0. 전역 상수 및 시간대 설정
# ==============================================================================
KST = datetime.timezone(datetime.timedelta(hours=9))
CLEAN_COLUMNS = [
    "특성분류",
    "대상집단",
    "연도",
    "과의존위험군_비율",
    "고위험군_비율",
    "잠재적위험군_비율",
    "일반사용자군_비율",
]
INVALID_CSV_MSG = (
    "이 파일에는 분석에 필요한 KOSIS 스마트폰 과의존위험군 데이터 구조가 없습니다. "
    "올바른 파일을 업로드해 주세요."
)


def apply_custom_css() -> None:
    """대시보드 UI(배너, 카드 박스, 위험도 배지, 기관 카드 정렬, 사이드바 타이틀)를 위한 CSS를 적용한다."""
    st.markdown(
        """
        <style>
        /* 전체 레이아웃 여백 조정 */
        .main .block-container {
            padding-top: 1.5rem;
            padding-bottom: 3rem;
        }
        /* 상단 그라데이션 히어로 배너 */
        .hero-banner {
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 55%, #4f46e5 100%);
            color: #ffffff;
            padding: 1.8rem 2rem;
            border-radius: 16px;
            box-shadow: 0 8px 24px rgba(30, 60, 114, 0.22);
            margin-bottom: 1.5rem;
        }
        .hero-banner h2 {
            color: #ffffff;
            margin: 0 0 0.5rem 0;
            font-size: 1.6rem;
            font-weight: 700;
            word-break: keep-all;
        }
        .hero-banner p {
            color: #e2e8f0;
            margin: 0;
            font-size: 1rem;
            line-height: 1.65;
            word-break: keep-all;
        }
        /* 둥근 모서리와 그림자가 적용된 일반 카드 박스 */
        .info-card {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 1.35rem 1.4rem;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
            margin-bottom: 1rem;
            height: 100%;
            word-break: keep-all;
        }
        .info-card h4 {
            margin-top: 0;
            margin-bottom: 0.65rem;
            color: #1e293b;
            font-size: 1.06rem;
            font-weight: 700;
        }
        .info-card p, .info-card li {
            color: #475569;
            font-size: 0.94rem;
            line-height: 1.65;
        }
        /* 탭 4 공공기관 카드: 동일 최소 높이 및 수평 정렬 유지 */
        .org-card {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 1.3rem 1.35rem;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
            margin-bottom: 0.75rem;
            min-height: 225px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            word-break: keep-all;
        }
        .org-card h4 {
            margin-top: 0;
            margin-bottom: 0.6rem;
            color: #1e293b;
            font-size: 1.04rem;
            font-weight: 700;
            line-height: 1.4;
        }
        .org-card p {
            color: #475569;
            font-size: 0.92rem;
            line-height: 1.6;
            margin-bottom: 0.5rem;
        }
        /* 파일 업로드 대기/안내 카드 */
        .upload-guide-card {
            background: linear-gradient(135deg, #f8fafc 0%, #eff6ff 100%);
            border: 1.5px dashed #3b82f6;
            border-radius: 14px;
            padding: 1.5rem 1.7rem;
            margin: 1rem 0 1.4rem 0;
            color: #1e293b;
            word-break: keep-all;
        }
        .upload-guide-card h4 {
            margin: 0 0 0.45rem 0;
            color: #1d4ed8;
            font-size: 1.08rem;
            font-weight: 700;
        }
        .upload-guide-card p {
            margin: 0;
            font-size: 0.95rem;
            line-height: 1.6;
            color: #334155;
        }
        /* 사이드바 브랜드 카드 및 타이틀 줄바꿈 방지 교정 */
        .sidebar-card {
            background: linear-gradient(145deg, #f8fafc 0%, #eef2ff 100%);
            border: 1px solid #cbd5e1;
            border-radius: 12px;
            padding: 0.95rem 0.85rem;
            margin-bottom: 1rem;
            word-break: keep-all;
        }
        .sidebar-card h3 {
            margin: 0 0 0.45rem 0;
            font-size: 0.95rem;
            font-weight: 700;
            letter-spacing: -0.025em;
            line-height: 1.35;
            color: #1e3a8a;
            word-break: keep-all;
        }
        .sidebar-card p {
            margin: 0.2rem 0;
            font-size: 0.83rem;
            color: #334155;
            line-height: 1.45;
            word-break: keep-all;
        }
        /* 위험도 단계별 컬러 배지 */
        .risk-badge {
            display: inline-block;
            padding: 0.35rem 0.95rem;
            border-radius: 999px;
            font-weight: 700;
            font-size: 0.95rem;
            color: #ffffff;
        }
        .badge-safe {
            background-color: #16a34a;
            box-shadow: 0 2px 8px rgba(22, 163, 74, 0.3);
        }
        .badge-warn {
            background-color: #ea580c;
            box-shadow: 0 2px 8px rgba(234, 88, 12, 0.3);
        }
        .badge-danger {
            background-color: #dc2626;
            box-shadow: 0 2px 8px rgba(220, 38, 38, 0.3);
        }
        /* 데이터 연결 상태 배지 */
        .status-pill-ready {
            display: inline-block;
            padding: 0.3rem 0.72rem;
            border-radius: 8px;
            font-size: 0.82rem;
            font-weight: 600;
            background-color: #dcfce7;
            color: #166534;
            margin-top: 0.35rem;
            word-break: keep-all;
        }
        .status-pill-wait {
            display: inline-block;
            padding: 0.3rem 0.72rem;
            border-radius: 8px;
            font-size: 0.82rem;
            font-weight: 600;
            background-color: #fef3c7;
            color: #92400e;
            margin-top: 0.35rem;
            word-break: keep-all;
        }
        /* 인사이트 하이라이트 박스 */
        .insight-box {
            background-color: #f8fafc;
            border-left: 5px solid #2563eb;
            border-radius: 8px;
            padding: 1rem 1.25rem;
            margin-top: 0.8rem;
            color: #1e293b;
            line-height: 1.65;
            word-break: keep-all;
        }
        /* 상담 요약 시트 카드 */
        .report-sheet {
            background-color: #ffffff;
            border: 1.5px solid #94a3b8;
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.05);
            word-break: keep-all;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_upload_guide_card(title: str, description: str) -> None:
    """파일 미업로드 시 안내 카드를 출력한다."""
    st.markdown(
        f"""
        <div class="upload-guide-card">
            <h4>📂 {title}</h4>
            <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# 1. CSV 업로드 파싱 및 KOSIS 다중 헤더 전처리 함수
# ==============================================================================
def read_csv_with_encodings(raw_bytes: bytes) -> tuple:
    """cp949, utf-8-sig, utf-8, euc-kr 순서로 CSV 바이트를 읽어 DataFrame(header=None)과 원문 텍스트를 반환한다."""
    for enc in ["cp949", "utf-8-sig", "utf-8", "euc-kr"]:
        try:
            text = raw_bytes.decode(enc)
            df_raw = pd.read_csv(io.StringIO(text), header=None)
            return df_raw, text
        except Exception:
            continue
    raise ValueError(INVALID_CSV_MSG)


def parse_kosis_multiheader_csv(df_raw: pd.DataFrame) -> pd.DataFrame:
    """
    KOSIS 스마트폰 과의존위험군 3단 다중 헤더 CSV를 동적으로 파싱하여 정제된 DataFrame을 반환한다.
    - 0행(3열~끝): 연도 (2016~2025)
    - 1행(3열~끝): 위험군구분 (과의존위험군, 일반사용자군)
    - 2행(3열~끝): 세부구분 (소계, 고위험군, 잠재적위험군)
    - 2022년 등 일반사용자군 열이 생략된 경우에도 고정 간격이 아닌 열별 동적 매핑으로 처리한다.
    """
    if df_raw.shape[0] < 4 or df_raw.shape[1] < 4:
        raise ValueError(INVALID_CSV_MSG)

    # KOSIS 3단 다중 헤더 핵심 키워드 검증
    row1_text = " ".join(df_raw.iloc[1, 3:].dropna().astype(str).tolist())
    row2_text = " ".join(df_raw.iloc[2, 3:].dropna().astype(str).tolist())
    if "과의존위험군" not in row1_text or (
        "소계" not in row2_text and "고위험" not in row2_text and "잠재적" not in row2_text
    ):
        raise ValueError(INVALID_CSV_MSG)

    # 병합 셀 공백을 대비해 0행(연도)과 1행(구분)을 좌측 값으로 보완
    year_headers = df_raw.iloc[0, 3:].ffill()
    group_headers = df_raw.iloc[1, 3:].ffill()
    sub_headers = df_raw.iloc[2, 3:]

    # 각 열 인덱스 -> (연도, 표준 컬럼명) 동적 매핑 테이블 생성
    col_mapping = {}
    has_overdep_col = False
    for col_idx in range(3, df_raw.shape[1]):
        year_raw = str(year_headers.loc[col_idx]) if pd.notna(year_headers.loc[col_idx]) else ""
        year_match = re.search(r"(20\d{2}|19\d{2})", year_raw)
        if not year_match:
            continue
        year_val = int(year_match.group(1))

        grp_raw = str(group_headers.loc[col_idx]).strip() if pd.notna(group_headers.loc[col_idx]) else ""
        sub_raw = str(sub_headers.loc[col_idx]).strip() if pd.notna(sub_headers.loc[col_idx]) else ""

        if "일반사용자" in grp_raw:
            metric_name = "일반사용자군_비율"
        elif "과의존위험군" in grp_raw:
            if "고위험" in sub_raw:
                metric_name = "고위험군_비율"
            elif "잠재적" in sub_raw:
                metric_name = "잠재적위험군_비율"
            else:
                metric_name = "과의존위험군_비율"
                has_overdep_col = True
        else:
            continue

        col_mapping[col_idx] = (year_val, metric_name)

    if not col_mapping or not has_overdep_col:
        raise ValueError(INVALID_CSV_MSG)

    # 3행부터 끝까지 데이터 행 순회 및 대상집단 규칙 적용
    records = []
    prev_cat = ""
    for row_idx in range(3, df_raw.shape[0]):
        row = df_raw.iloc[row_idx]
        col0 = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""
        col1 = str(row.iloc[1]).strip() if pd.notna(row.iloc[1]) else ""
        col2 = str(row.iloc[2]).strip() if pd.notna(row.iloc[2]) else ""

        if not col0 and prev_cat:
            col0 = prev_cat
        else:
            prev_cat = col0

        if not col0 and not col1:
            continue

        # 대상집단 지정 규칙: 0열이 '전체' -> '전체', 2열이 '소계'가 아니면 -> 2열, 그 외 -> 1열
        if col0 == "전체":
            target_group = "전체"
        elif col2 and col2 != "소계":
            target_group = col2
        else:
            target_group = col1

        # 연도별로 수치 수집 ('-' 등 비수치 문자는 NaN 처리)
        yearly_bucket = {}
        for col_idx, (year_val, metric_name) in col_mapping.items():
            raw_val = row.iloc[col_idx]
            num_val = pd.to_numeric(raw_val, errors="coerce")
            yearly_bucket.setdefault(year_val, {})[metric_name] = num_val

        for year_val, metrics in yearly_bucket.items():
            overdep = metrics.get("과의존위험군_비율", float("nan"))
            high_risk = metrics.get("고위험군_비율", float("nan"))
            pot_risk = metrics.get("잠재적위험군_비율", float("nan"))
            normal_user = metrics.get("일반사용자군_비율", float("nan"))

            # 과의존위험군 비율 결측 행 제외
            if pd.isna(overdep):
                continue

            # 2022년 등 일반사용자군 열이 생략된 연도는 '100.0 - 과의존위험군 소계'로 자동 계산
            if pd.isna(normal_user):
                normal_user = round(100.0 - float(overdep), 1)

            records.append(
                {
                    "특성분류": col0,
                    "대상집단": target_group,
                    "연도": int(year_val),
                    "과의존위험군_비율": float(overdep),
                    "고위험군_비율": float(high_risk) if pd.notna(high_risk) else 0.0,
                    "잠재적위험군_비율": float(pot_risk) if pd.notna(pot_risk) else 0.0,
                    "일반사용자군_비율": float(normal_user),
                }
            )

    clean_df = pd.DataFrame(records, columns=CLEAN_COLUMNS)
    if clean_df.empty:
        raise ValueError(INVALID_CSV_MSG)
    return clean_df


# ==============================================================================
# 2. 사이드바 UI 구성 함수 (직접 업로드 전용)
# ==============================================================================
def render_sidebar() -> str:
    """좌측 사이드바(브랜드 카드, CSV 직접 업로드 위젯, 상태 배지, AI API 키 설정)를 렌더링한다."""
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-card">
                <h3>🧠 디지털 도파민 밸런스 연구소</h3>
                <p>공공데이터와 AI 기반 스마트폰·숏폼 이용 습관 진단 플랫폼</p>
                <p style="margin-top:0.5rem; color:#475569;">
                    <strong>데이터 출처:</strong><br/>
                    과학기술정보통신부·NIA 스마트폰 과의존 실태조사 (2016-2025)
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.subheader("📂 데이터 설정")
        uploaded_file = st.file_uploader("KOSIS 원본 CSV 업로드", type=["csv"])

        if uploaded_file is None:
            st.session_state.df = pd.DataFrame()
            st.session_state.raw_text = ""
            st.session_state.data_status = "CSV 파일 대기 중 (파일을 업로드해 주세요)"
            st.session_state.uploaded_filename = None
            st.session_state.diagnosis = None
            st.markdown(
                '<div class="status-pill-wait">⏳ CSV 파일 대기 중 (파일을 업로드해 주세요)</div>',
                unsafe_allow_html=True,
            )
        else:
            # 새 파일이 업로드된 경우 기존 진단 결과 초기화
            if st.session_state.get("uploaded_filename") != uploaded_file.name:
                st.session_state.diagnosis = None
                st.session_state.uploaded_filename = uploaded_file.name

            try:
                df_raw, raw_text = read_csv_with_encodings(uploaded_file.getvalue())
                clean_df = parse_kosis_multiheader_csv(df_raw)
                st.session_state.df = clean_df
                st.session_state.raw_text = raw_text
                st.session_state.data_status = f"업로드 완료 ({uploaded_file.name})"

                st.markdown(
                    f'<div class="status-pill-ready">✅ 업로드 완료 ({uploaded_file.name})</div>',
                    unsafe_allow_html=True,
                )
                st.caption(f"정제된 통계 레코드: {len(clean_df):,}건")
            except Exception:
                st.session_state.df = pd.DataFrame()
                st.session_state.raw_text = ""
                st.session_state.data_status = "올바른 KOSIS CSV 파일이 필요합니다"
                st.error(INVALID_CSV_MSG)

        st.divider()
        st.subheader("🤖 AI 정밀 진단 엔진 설정")
        api_key = st.text_input(
            "OpenAI 또는 Gemini API 키",
            type="password",
            placeholder="sk-... 또는 AIza...",
        )
        st.caption(
            "💡 API 키를 입력하지 않아도 내장된 정밀 진단 엔진을 통해 모든 진단 및 맞춤 처방 기능이 정상 작동합니다."
        )

    return api_key


# ==============================================================================
# 3. 탭 1: 서비스 소개 및 현황 함수
# ==============================================================================
def extract_group_metric(df: pd.DataFrame, keyword: str, exact: bool = True) -> dict | None:
    """업로드된 DataFrame에서 특정 대상집단의 최신 연도 및 기준 연도 대비 증감 수치를 추출한다."""
    if exact:
        sub = df[df["대상집단"] == keyword]
    else:
        sub = df[df["대상집단"].astype(str).str.contains(keyword, na=False)]

    if sub.empty:
        return None

    latest_yr = int(sub["연도"].max())
    base_yr = 2016 if 2016 in sub["연도"].values else int(sub["연도"].min())

    latest_row = sub[sub["연도"] == latest_yr].iloc[0]
    base_row = sub[sub["연도"] == base_yr].iloc[0]

    latest_val = float(latest_row["과의존위험군_비율"])
    high_val = float(latest_row["고위험군_비율"])
    diff = latest_val - float(base_row["과의존위험군_비율"])
    return {
        "latest_year": latest_yr,
        "base_year": base_yr,
        "value": latest_val,
        "high_risk": high_val,
        "delta": diff,
    }


def render_tab1_metrics(df: pd.DataFrame) -> None:
    """파일 업로드 여부에 따라 탭 1의 핵심 지표 요약 영역을 렌더링한다."""
    if df.empty:
        st.subheader("📊 국가 스마트폰 과의존 실태조사 핵심 지표 요약")
        render_upload_guide_card(
            "국가 통계 핵심 지표 대기 중",
            "좌측 사이드바에서 KOSIS 통계 CSV 파일을 업로드하면 국가 통계 핵심 지표가 자동으로 계산되어 표시됩니다.",
        )
        return

    latest_year = int(df["연도"].max())
    st.subheader(f"📊 {latest_year}년 국가 스마트폰 과의존 실태조사 핵심 지표 (자동 추출)")

    m_total = extract_group_metric(df, "전체", exact=True)
    m_univ = extract_group_metric(df, "대학생", exact=True)
    m_20s = extract_group_metric(df, "20대", exact=True)
    m_teen = extract_group_metric(df, "청소년", exact=False)
    m_middle = extract_group_metric(df, "중학생", exact=True)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if m_total:
            st.metric(
                "전 국민 과의존 위험군",
                f"{m_total['value']:.1f}%",
                f"{m_total['delta']:+.1f}%p ({m_total['base_year']}년 대비)",
            )
        else:
            st.metric("전 국민 과의존 위험군", "데이터 없음")

    with c2:
        if m_univ:
            st.metric(
                "대학생 과의존 위험군",
                f"{m_univ['value']:.1f}%",
                f"{m_univ['delta']:+.1f}%p (고위험군 {m_univ['high_risk']:.1f}%)",
            )
        else:
            st.metric("대학생 과의존 위험군", "데이터 없음")

    with c3:
        if m_20s:
            st.metric(
                "20대 과의존 위험군",
                f"{m_20s['value']:.1f}%",
                f"{m_20s['delta']:+.1f}%p ({m_20s['base_year']}년 대비)",
            )
        else:
            st.metric("20대 과의존 위험군", "데이터 없음")

    with c4:
        if m_teen:
            extra_txt = (
                f"중학생 {m_middle['value']:.1f}%"
                if m_middle
                else f"{m_teen['base_year']}년 대비"
            )
            st.metric(
                "청소년 과의존 위험군",
                f"{m_teen['value']:.1f}%",
                f"{m_teen['delta']:+.1f}%p ({extra_txt})",
            )
        else:
            st.metric("청소년 과의존 위험군", "데이터 없음")


def render_tab_overview() -> None:
    """탭 1: 서비스 소개, 핵심 지표 요약, 작동 원리, 판정 기준, 30초 팝콘 브레인 체크를 출력한다."""
    st.markdown(
        """
        <div class="hero-banner">
            <h2>⚡ 15초의 쾌감이 앗아가는 집중력, 지금 당신의 도파민 밸런스는 안전합니까?</h2>
            <p>
                쇼츠·릴스·틱톡으로 대표되는 초단기 세로형 숏폼 콘텐츠가 일상을 지배하면서,
                예고 없는 알고리즘 자극에 두뇌 보상 회로가 과부하되는 '디지털 도파민 피로'가 빠르게 확산되고 있습니다.
                국가 통계 데이터와 행동 패턴 정밀 진단을 통해 나의 현주소를 확인하고 지속 가능한 디지털 균형을 회복하세요.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 업로드 데이터 기반 핵심 지표 요약 (미업로드 시 안내 박스 출력)
    df = st.session_state.get("df", pd.DataFrame())
    render_tab1_metrics(df)

    st.markdown("---")
    st.subheader("🔍 왜 지금 '숏폼 과의존'에 주목해야 하는가?")
    # 괄호 뒤 별표(**)와 조사가 붙어 마크다운이 깨지는 현상을 방지하기 위해 HTML <strong> 태그 사용
    st.markdown(
        """
        <p style="font-size:1rem; line-height:1.75; color:#1e293b; word-break:keep-all;">
            최근 짧은 세로형 영상(숏폼)의 폭발적 확산은 특히 대학생과 청년층의 일상 리듬을 크게 흔들고 있습니다.
            잠자리에 들기 전 '딱 10분만 보자'고 켠 화면이 새벽까지 이어지는
            <strong>취침 전 수면 지연(베드타임 프로크래스티네이션)</strong>은 만성 수면 부족과 주간 피로를 유발합니다.
            또한 15초에서 60초마다 강한 시청각 자극이 교체되는 환경에 장시간 노출되면,
            긴 글이나 강의처럼 보상이 늦게 찾아오는 과제에 집중하지 못하는
            <strong>주의집중력 단편화(팝콘 브레인 현상)</strong>가 심화되어 결국 학습 효율 저하와 일상 통제력 상실로 이어지게 됩니다.
        </p>
        """,
        unsafe_allow_html=True,
    )

    # 숏폼 몰입을 유발하는 2가지 작동 원리 (2열 커스텀 디자인 카드)
    st.subheader("⚙️ 숏폼 무한 몰입을 유발하는 2가지 핵심 원리")
    col_l, col_r = st.columns(2)
    with col_l:
        st.markdown(
            """
            <div class="info-card">
                <h4>🧠 1. 두뇌 보상 시스템과 도파민 루프</h4>
                <p>
                    다음 영상에 어떤 자극이 나올지 예측할 수 없을 때 뇌에서는 기대감과 함께
                    <strong>'보상 예측 오류(Reward Prediction Error)'</strong>가 발생하며 강력한 도파민 스파이크가 일어납니다.
                    이처럼 인위적으로 높은 도파민 분비가 반복되면 두뇌는 균형을 맞추기 위해
                    <strong>기본 도파민 기준선(Baseline)을 낮추게 되며</strong>, 그 결과 스마트폰을 내려놓은 일상 활동에서는
                    쉽게 무기력감과 극심한 지루함을 느끼게 됩니다.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_r:
        st.markdown(
            """
            <div class="info-card">
                <h4>📱 2. 플랫폼 인터페이스와 추천 알고리즘</h4>
                <p>
                    숏폼 플랫폼은 콘텐츠의 끝을 알리는 <strong>종결 단서(Stopping Cue)를 제거</strong>한
                    무한 스크롤과 자동 재생 인터페이스를 채택하여 사용자가 멈출 타이밍을 스스로 인지하기 어렵게 설계되어 있습니다.
                    여기에 시청 시간과 반응 데이터를 학습해 가끔씩 취향 저격 영상을 배치하는
                    <strong>'간헐적 강화(변동 비율 보상)'</strong> 추천 알고리즘이 결합되면서,
                    능동적 선택권은 약화되고 무의식적 스크롤이 끊임없이 지속됩니다.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 국가 공인 스마트폰 과의존 실태조사 기준 안내 표
    st.subheader("📋 국가 공인 스마트폰 과의존 실태조사 판정 기준")
    tab_col1, tab_col2 = st.columns(2)
    with tab_col1:
        st.markdown("**핵심 측정 3대 요인**")
        factors_df = pd.DataFrame(
            [
                {"측정 요인": "조절실패", "의미": "스스로 정한 이용 목표를 초과하여 사용하고, 이용을 멈추거나 줄이려 해도 통제가 어려운 상태"},
                {"측정 요인": "현저성", "의미": "일상의 다른 활동이나 대인관계보다 스마트폰·숏폼 이용이 가장 중요하고 우선적인 관심이 되는 상태"},
                {"측정 요인": "문제적 결과", "의미": "과도한 이용으로 인해 수면 부족, 학업·업무 집중 저하, 신체적 피로 등 부정적 결과를 겪고도 지속하는 상태"},
            ]
        )
        st.table(factors_df)
    with tab_col2:
        st.markdown("**위험군 분류 및 판정 기준**")
        groups_df = pd.DataFrame(
            [
                {"분류 단계": "고위험군", "판정 기준 및 상태 특성": "조절실패·현저성·문제적 결과 3요인이 모두 심화되어 전문 상담과 적극적 개입이 필요한 상태"},
                {"분류 단계": "잠재적위험군", "판정 기준 및 상태 특성": "이용 조절력이 저하되기 시작하고 일상 지장 징후가 나타나 예방적 습관 교정이 필요한 상태"},
                {"분류 단계": "일반사용자군", "판정 기준 및 상태 특성": "목적에 맞게 스마트폰을 능동적으로 활용하며 스스로 이용 시간을 안정적으로 통제하는 상태"},
            ]
        )
        st.table(groups_df)

    # 인터랙티브 미니 코너: 30초 팝콘 브레인 신호 체크
    st.markdown("---")
    st.subheader("⏱️ 30초 팝콘 브레인 신호 체크")
    st.write("최근 일주일 동안 아래의 도파민 피로 신호를 경험했다면 모두 체크해 보세요.")

    signals = [
        "1. 3분 이상 긴 영상이나 텍스트를 읽을 때 답답해서 배속 재생하거나 넘겨버린다.",
        "2. 엘리베이터 대기, 신호등 앞 등 10초의 틈만 생겨도 무의식적으로 스마트폰을 켠다.",
        "3. 잠들기 전 '하나만 더' 하다가 예정보다 30분 이상 늦게 잠든 적이 주 3회 이상이다.",
        "4. 숏폼을 끄고 나면 방금 무엇을 봤는지 기억나지 않거나 공허함과 피로감이 몰려온다.",
        "5. 특별한 알람이 울리지 않았는데도 습관적으로 화면을 켜서 앱을 확인한다.",
    ]
    checked_count = 0
    for idx, label in enumerate(signals):
        if st.checkbox(label, key=f"popcorn_check_{idx}"):
            checked_count += 1

    st.progress(checked_count / len(signals))

    if checked_count == 0:
        st.success("현재 체크된 피로 신호가 없습니다. 건강한 디지털 균형을 유지하고 계시네요!")
    elif checked_count <= 2:
        st.info(
            f"체크 항목 {checked_count}/5개: 초기 도파민 피로 신호가 감지되었습니다. "
            "취침 전 30분 스크린 오프 루틴만으로도 빠르게 회복할 수 있습니다."
        )
    elif checked_count <= 4:
        st.warning(
            f"체크 항목 {checked_count}/5개: 팝콘 브레인 주의 단계입니다! "
            "탭 3에서 정밀 진단을 진행하고 나만의 3일 디톡스 처방전을 받아보세요."
        )
    else:
        st.error(
            f"체크 항목 {checked_count}/5개: 디지털 도파민 과부하 고위험 신호입니다! "
            "즉각적인 시청 환경 재설계와 전문적인 디지털 디톡스 실천이 필요합니다."
        )


# ==============================================================================
# 4. 탭 2: 국가 통계 데이터 분석 함수
# ==============================================================================
def render_tab_statistics() -> None:
    """탭 2: KOSIS 국가 통계 데이터 탐색, 시각화(누적 막대, 10년 추이), 자동 인사이트를 출력한다."""
    st.header("📈 국가 스마트폰 과의존 통계 데이터 분석")

    df = st.session_state.get("df", pd.DataFrame())
    raw_text = st.session_state.get("raw_text", "")
    if df.empty:
        render_upload_guide_card(
            "KOSIS 통계 CSV 파일을 먼저 업로드해 주세요",
            "좌측 사이드바의 [KOSIS 원본 CSV 업로드] 버튼을 통해 '스마트폰_과의존위험군' CSV 파일을 업로드하면 "
            "다중 헤더 자동 정제, 연도·특성별 필터링, 10개년 추이 시각화가 즉시 활성화됩니다.",
        )
        return

    # 원본 데이터 확인 expander
    with st.expander("📄 원본 CSV 데이터 및 정제 결과 미리보기"):
        st.caption(f"현재 데이터 출처: {st.session_state.get('data_status', '')} | 정제된 총 행 수: {len(df):,}행")
        st.markdown("**원본 CSV 상위 12줄**")
        st.text("\n".join(raw_text.splitlines()[:12]))
        st.markdown("**정제된 분석용 데이터프레임 미리보기 (상위 15행)**")
        st.dataframe(df.head(15), use_container_width=True, hide_index=True)

    # 대화형 필터 영역 (버튼 없이 선택 즉시 자동 업데이트)
    st.subheader("🎛️ 대화형 통계 필터")
    preferred_cats = ["연령대별", "학령별", "직업별", "성별", "도시규모별"]
    available_cats = [c for c in preferred_cats if c in df["특성분류"].unique()]
    if not available_cats:
        available_cats = sorted(df["특성분류"].dropna().unique().tolist())

    default_cat_idx = available_cats.index("학령별") if "학령별" in available_cats else 0
    min_year = int(df["연도"].min())
    max_year = int(df["연도"].max())
    default_year = 2025 if 2025 in df["연도"].values else max_year

    f_col1, f_col2 = st.columns([1, 2])
    with f_col1:
        selected_cat = st.selectbox("특성분류 선택", available_cats, index=default_cat_idx)
    with f_col2:
        if min_year == max_year:
            selected_year = min_year
            st.info(f"단일 연도 데이터({min_year}년)가 로드되었습니다.")
        else:
            selected_year = st.slider("기준 연도 선택", min_value=min_year, max_value=max_year, value=default_year)

    # 시각화 1: 선택 연도 집단별 세부 위험군 누적 가로 막대그래프
    st.subheader(f"1️⃣ {selected_year}년 [{selected_cat}] 세부 위험군 구성 비교")
    year_cat_df = df[(df["특성분류"] == selected_cat) & (df["연도"] == selected_year)].copy()

    if year_cat_df.empty:
        st.info(f"{selected_year}년 '{selected_cat}' 데이터가 존재하지 않습니다.")
    else:
        year_cat_df = (
            year_cat_df.groupby("대상집단", as_index=False)[
                ["과의존위험군_비율", "고위험군_비율", "잠재적위험군_비율", "일반사용자군_비율"]
            ]
            .mean()
            .sort_values("과의존위험군_비율", ascending=False)
        )
        melt_df = year_cat_df.melt(
            id_vars=["대상집단", "과의존위험군_비율"],
            value_vars=["고위험군_비율", "잠재적위험군_비율"],
            var_name="위험군구분",
            value_name="비율",
        )
        melt_df["위험군구분"] = melt_df["위험군구분"].replace(
            {"고위험군_비율": "고위험군", "잠재적위험군_비율": "잠재적위험군"}
        )

        stacked_bar = (
            alt.Chart(melt_df)
            .mark_bar(cornerRadiusTopRight=3, cornerRadiusBottomRight=3)
            .encode(
                x=alt.X("비율:Q", stack="zero", title="비율 (%)"),
                y=alt.Y(
                    "대상집단:N",
                    sort=alt.EncodingSortField(field="과의존위험군_비율", order="descending"),
                    title="대상집단",
                ),
                color=alt.Color(
                    "위험군구분:N",
                    title="세부 위험군",
                    scale=alt.Scale(domain=["고위험군", "잠재적위험군"], range=["#dc2626", "#f59e0b"]),
                ),
                tooltip=[
                    alt.Tooltip("대상집단:N", title="대상집단"),
                    alt.Tooltip("위험군구분:N", title="구분"),
                    alt.Tooltip("비율:Q", title="세부 비율(%)", format=".1f"),
                    alt.Tooltip("과의존위험군_비율:Q", title="총 과의존위험군(%)", format=".1f"),
                ],
            )
            .properties(height=max(260, len(year_cat_df) * 45))
        )
        st.altair_chart(stacked_bar, use_container_width=True)

    # 시각화 2: 연도별 10개년 장기 추이 비교 다중 선그래프 (x축 가로 정렬 labelAngle=0)
    st.subheader(f"2️⃣ {min_year}-{max_year}년 장기 과의존 위험군 추이 비교")
    all_groups = sorted(df["대상집단"].dropna().unique().tolist())
    preferred_defaults = ["전체", "20대", "대학생", "청소년(만10~19세)"]
    default_groups = [g for g in preferred_defaults if g in all_groups]
    if not default_groups and all_groups:
        default_groups = all_groups[:4]

    selected_groups = st.multiselect(
        "장기 추이를 비교할 대상집단을 선택하세요 (선택 즉시 그래프 반영)",
        options=all_groups,
        default=default_groups,
    )

    if selected_groups:
        trend_df = (
            df[df["대상집단"].isin(selected_groups)]
            .groupby(["대상집단", "연도"], as_index=False)["과의존위험군_비율"]
            .mean()
        )
        line_chart = (
            alt.Chart(trend_df)
            .mark_line(point=alt.OverlayMarkDef(size=65, filled=True), strokeWidth=2.6)
            .encode(
                x=alt.X("연도:O", title="조사 연도", axis=alt.Axis(labelAngle=0)),
                y=alt.Y("과의존위험군_비율:Q", title="과의존위험군 비율 (%)", scale=alt.Scale(zero=False)),
                color=alt.Color("대상집단:N", title="대상집단"),
                tooltip=[
                    alt.Tooltip("연도:O", title="연도"),
                    alt.Tooltip("대상집단:N", title="대상집단"),
                    alt.Tooltip("과의존위험군_비율:Q", title="과의존위험군(%)", format=".1f"),
                ],
            )
            .properties(height=360)
        )
        st.altair_chart(line_chart, use_container_width=True)
    else:
        st.info("비교할 대상집단을 하나 이상 선택해 주세요.")

    # 차트 하단 자동 계산 인사이트 요약 카드
    render_statistics_insight_card(df, selected_cat, selected_year, selected_groups)


def render_statistics_insight_card(
    df: pd.DataFrame, selected_cat: str, selected_year: int, selected_groups: list
) -> None:
    """선택된 통계 데이터에서 최고 위험군 집단과 기준 연도 대비 최대 증가 집단을 자동 계산해 출력한다."""
    cat_year_df = df[(df["특성분류"] == selected_cat) & (df["연도"] == selected_year)]
    top_text = "해당 연도 및 특성분류 데이터가 부족하여 최고 위험군을 산출할 수 없습니다."
    if not cat_year_df.empty:
        top_row = cat_year_df.sort_values("과의존위험군_비율", ascending=False).iloc[0]
        top_text = (
            f"{selected_year}년 [{selected_cat}] 내 과의존 위험군 비율이 가장 높은 집단은 "
            f"<strong>{top_row['대상집단']}({top_row['과의존위험군_비율']:.1f}%)</strong>이며, "
            f"이 중 고위험군은 <strong>{top_row['고위험군_비율']:.1f}%</strong>입니다."
        )

    base_year = 2016 if 2016 in df["연도"].values else int(df["연도"].min())
    cat_df = df[df["특성분류"] == selected_cat]
    if cat_df.empty and selected_groups:
        cat_df = df[df["대상집단"].isin(selected_groups)]

    pivot_df = cat_df.pivot_table(
        index="대상집단", columns="연도", values="과의존위험군_비율", aggfunc="mean"
    )
    inc_text = f"{base_year}년과 {selected_year}년을 동시에 비교할 수 있는 집단이 없습니다."
    if base_year in pivot_df.columns and selected_year in pivot_df.columns and base_year != selected_year:
        diff_series = (pivot_df[selected_year] - pivot_df[base_year]).dropna()
        if not diff_series.empty:
            max_group = diff_series.idxmax()
            max_diff = diff_series.max()
            start_v = pivot_df.loc[max_group, base_year]
            end_v = pivot_df.loc[max_group, selected_year]
            inc_text = (
                f"{base_year}년 대비 {selected_year}년 과의존 위험군이 가장 크게 증가한 집단은 "
                f"<strong>{max_group}</strong>으로, {start_v:.1f}%에서 {end_v:.1f}%로 "
                f"<strong>{max_diff:+.1f}%p</strong> 변화했습니다."
            )

    st.markdown(
        f"""
        <div class="insight-box">
            <strong>📌 데이터 인사이트 자동 요약</strong><br/>
            • {top_text}<br/>
            • {inc_text}
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# 5. 탭 3: AI 도파민 진단 및 처방 함수
# ==============================================================================
def get_peer_latest_stats(df: pd.DataFrame, target_group: str) -> dict:
    """업로드된 데이터에서 선택된 비교 기준 집단의 최신 연도(우선 2025년) 과의존 통계를 조회한다."""
    sub = df[df["대상집단"] == target_group]
    if sub.empty:
        sub = df

    target_yr = 2025 if 2025 in sub["연도"].values else int(sub["연도"].max())
    row = sub[sub["연도"] == target_yr].iloc[0]
    return {
        "연도": int(row["연도"]),
        "과의존위험군_비율": float(row["과의존위험군_비율"]),
        "고위험군_비율": float(row["고위험군_비율"]),
        "잠재적위험군_비율": float(row["잠재적위험군_비율"]),
        "일반사용자군_비율": float(row["일반사용자군_비율"]),
    }


def extract_json_text(raw_text: str) -> str:
    """AI 응답 텍스트에 마크다운 코드 블록이 포함된 경우 순수 JSON 본문만 추출한다."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def generate_builtin_diagnosis(
    target_group: str,
    watch_hours: float,
    situations: list,
    q_scores: tuple,
    user_concern: str,
    peer_stats: dict,
) -> dict:
    """API 키 미입력 또는 호출 오류 시 정교한 내장 진단 엔진으로 2트랙 분석 및 3일 처방전을 생성한다."""
    q1_s, q2_s, q3_s = q_scores
    situation_text = ", ".join(situations) if situations else "특정되지 않은 일상 시간"

    # 종합 위험도 점수 산정 (100점 만점: 시청시간 최대 40점 + 3대 요인 최대 45점 + 시청상황 다양성 최대 15점)
    time_pts = min(watch_hours * 5.0, 40.0)
    factor_pts = ((q1_s + q2_s + q3_s - 3) / 6.0) * 45.0
    sit_pts = min(len(situations) * 3.0, 15.0)
    total_score = int(round(min(max(time_pts + factor_pts + sit_pts, 5.0), 100.0)))

    if total_score < 40:
        risk_level = "안정 단계"
        badge_class = "badge-safe"
    elif total_score < 70:
        risk_level = "잠재적 위험 단계"
        badge_class = "badge-warn"
    else:
        risk_level = "고위험 주의 단계"
        badge_class = "badge-danger"

    # 트랙 1: 이용 습관 및 두뇌 피로도 분석
    sleep_flag = "취침 직전 침대에서" in situations
    procrastinate_flag = "공부·과제 시작 전 미루기용" in situations
    habit_parts = [
        f"하루 평균 {watch_hours:.1f}시간의 숏폼 노출은 뇌의 보상 회로를 반복 자극하여 기본 도파민 기준선을 낮출 수 있습니다.",
        f"참고로 {peer_stats['연도']}년 기준 '{target_group}' 집단의 과의존 위험군 비율은 {peer_stats['과의존위험군_비율']:.1f}%에 달합니다.",
    ]
    if q1_s >= 3:
        habit_parts.append("특히 목표 시간을 넘겨서까지 시청을 지속하는 조절 실패 경향이 뚜렷하게 관찰됩니다.")
    if sleep_flag:
        habit_parts.append("취침 직전 침대에서의 시청은 수면 지연과 멜라토닌 분비 억제를 초래해 다음 날의 실행 통제력을 더욱 약화시킵니다.")
    if procrastinate_flag:
        habit_parts.append("과제나 업무 시작 전 회피 수단으로 숏폼을 사용할 경우, 고난도 집중 과제에 대한 뇌의 내성이 빠르게 감소합니다.")
    if user_concern.strip():
        habit_parts.append("작성하신 고민에서도 볼 수 있듯 반복되는 야간·회피 시청 패턴을 끊기 위한 즉각적인 리듬 재조정이 필요합니다.")

    # 트랙 2: 시청 환경 및 알고리즘 노출 분석
    env_parts = [
        f"주 시청 상황({situation_text})에서 이어지는 반복 시청은 개인화 추천 알고리즘의 변동 비율 강화(간헐적 보상) 구조에 장시간 노출되고 있음을 의미합니다."
    ]
    if q2_s >= 2 or "특별한 이유 없이 습관적으로" in situations:
        env_parts.append("단말기 접근성이 높은 환경과 자동 재생 인터페이스가 결합되면서, 명확한 시청 목적 없이도 자동적으로 피드를 탐색하는 수동적 이용 패턴이 자리 잡았습니다.")
    if q3_s >= 2:
        env_parts.append("이미 일상 기능이나 컨디션에 체감되는 영향이 나타나고 있으므로 물리적 마찰 설계를 통한 환경 차단이 시급합니다.")

    target_limit = max(round(watch_hours * 0.55, 1), 0.5)
    prescription = [
        {
            "일차": "1일차: 시각·물리적 마찰 설계",
            "핵심 목표": "무의식적 앱 실행 경로 차단",
            "실천 가이드": (
                f"스마트폰 화면을 흑백 모드로 전환하고, 숏폼 앱을 홈 화면에서 숨겨 폴더 깊숙이 이동시킵니다. "
                f"주 시청 환경({situation_text}) 중 특히 취침 1시간 전에는 충전기를 침대 반경 2m 밖에 배치하세요."
            ),
        },
        {
            "일차": "2일차: 시간 경계 및 저자극 대체 보상",
            "핵심 목표": f"일일 시청량 {target_limit:.1f}시간 이내 제한",
            "실천 가이드": (
                f"OS 스크린타임/디지털 웰빙 앱에서 숏폼 일일 제한 타이머를 {target_limit:.1f}시간으로 설정합니다. "
                "스크롤 충동이 올라올 때마다 5분 산책, 가벼운 스트레칭, 종이책 5페이지 읽기로 즉시 전환하세요."
            ),
        },
        {
            "일차": "3일차: 능동적 미디어 소비 및 루틴 고정",
            "핵심 목표": "목적 기반 탐색 습관 회복",
            "실천 가이드": (
                "추천 알고리즘 피드 시청을 중단하고 검색으로 직접 고른 10분 이상 장편 콘텐츠만 시청합니다. "
                "하루를 마무리하며 줄어든 시청 시간 동안 완수한 일과를 기록해 자기 효능감을 강화하세요."
            ),
        },
    ]

    return {
        "total_score": total_score,
        "risk_level": risk_level,
        "badge_class": badge_class,
        "habit_analysis": " ".join(habit_parts),
        "env_analysis": " ".join(env_parts),
        "prescription": prescription,
        "source": "내장 정밀 진단 엔진",
    }


def call_ai_diagnosis_api(
    api_key: str,
    target_group: str,
    watch_hours: float,
    situations: list,
    q_labels: tuple,
    q_scores: tuple,
    user_concern: str,
    peer_stats: dict,
) -> tuple:
    """
    API 키가 있으면 사용자 고민과 공공데이터 수치를 포함한 프롬프트로 OpenAI 또는 Gemini(gemini-2.5-flash)를 호출하고,
    미입력 또는 호출 오류 시 내장 정밀 진단 엔진으로 대체한다.
    """
    builtin = generate_builtin_diagnosis(
        target_group, watch_hours, situations, q_scores, user_concern, peer_stats
    )
    if not api_key or not api_key.strip():
        return builtin, None

    clean_key = api_key.strip()
    situation_text = ", ".join(situations) if situations else "특정 상황 없음"
    concern_text = user_concern.strip() if user_concern.strip() else "별도 입력 없음"

    prompt = (
        "당신은 디지털 웰빙 및 행동 습관 개선 전문 코치입니다. "
        "(주의: 특정 대학 학과명이나 전공 명칭은 절대 언급하지 말고 전문적인 디지털 웰빙 서비스 톤앤매너로 작성하세요.)\n"
        "아래 사용자의 숏폼 자가진단 정보, 직접 작성한 이용 고민, 그리고 국가 실태조사 공공데이터 수치를 종합해 "
        "개인화된 원인 분석과 맞춤형 3일 디지털 디톡스 처방전을 JSON으로 작성하세요.\n\n"
        "[사용자 자가진단 및 고민]\n"
        f"- 비교 기준 집단: {target_group}\n"
        f"- 일평균 숏폼 시청 시간: {watch_hours}시간\n"
        f"- 주 시청 상황: {situation_text}\n"
        f"- 조절실패(목표 시간 초과 시청): {q_labels[0]}\n"
        f"- 현저성(타 활동 중 지속적 떠올림): {q_labels[1]}\n"
        f"- 문제적 결과(수면·집중 저하): {q_labels[2]}\n"
        f"- 사용자 구체적 고민: {concern_text}\n\n"
        "[선택 집단 국가 통계 데이터]\n"
        f"- 기준 연도: {peer_stats['연도']}년\n"
        f"- {target_group} 과의존 위험군 비율: {peer_stats['과의존위험군_비율']:.1f}% "
        f"(고위험군 {peer_stats['고위험군_비율']:.1f}%, 잠재적위험군 {peer_stats['잠재적위험군_비율']:.1f}%, "
        f"일반사용자군 {peer_stats['일반사용자군_비율']:.1f}%)\n"
        f"- 참고 산출 점수: {builtin['total_score']}점 ({builtin['risk_level']})\n\n"
        "반드시 아래 JSON 스키마로만 응답하세요:\n"
        "{\n"
        '  "total_score": 0~100 정수,\n'
        '  "risk_level": "안정 단계" 또는 "잠재적 위험 단계" 또는 "고위험 주의 단계",\n'
        '  "habit_analysis": "사용자의 고민과 또래 공공데이터 수치를 인용한 이용 습관 및 두뇌 피로도 분석 (3~4문장)",\n'
        '  "env_analysis": "사용자 시청 상황과 고민에 맞춘 시청 환경 및 알고리즘 노출 분석 (3~4문장)",\n'
        '  "prescription": [\n'
        '    {"일차": "1일차: ...", "핵심 목표": "...", "실천 가이드": "사용자 고민을 해결할 구체적 행동"},\n'
        '    {"일차": "2일차: ...", "핵심 목표": "...", "실천 가이드": "사용자 고민을 해결할 구체적 행동"},\n'
        '    {"일차": "3일차: ...", "핵심 목표": "...", "실천 가이드": "사용자 고민을 해결할 구체적 행동"}\n'
        "  ]\n"
        "}"
    )

    try:
        if clean_key.startswith("AIza"):
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.5-flash:generateContent?key={clean_key}"
            )
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json"},
            }
            resp = requests.post(url, json=payload, timeout=25)
            resp.raise_for_status()
            content = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        else:
            url = "https://api.openai.com/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {clean_key}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": "gpt-4o-mini",
                "messages": [{"role": "user", "content": prompt}],
                "response_format": {"type": "json_object"},
                "temperature": 0.4,
            }
            resp = requests.post(url, headers=headers, json=payload, timeout=25)
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]

        parsed = json.loads(extract_json_text(content))
        required = ["total_score", "risk_level", "habit_analysis", "env_analysis", "prescription"]
        if not all(k in parsed for k in required):
            raise ValueError("AI 응답 필드가 누락되었습니다.")

        score = int(parsed["total_score"])
        level = str(parsed["risk_level"])
        if "고위험" in level or score >= 70:
            badge_class = "badge-danger"
        elif "잠재" in level or score >= 40:
            badge_class = "badge-warn"
        else:
            badge_class = "badge-safe"

        parsed["total_score"] = score
        parsed["badge_class"] = badge_class
        parsed["source"] = "AI 맞춤형 정밀 분석 (생성형 AI)"
        return parsed, None
    except Exception as err:
        return builtin, f"AI API 호출 중 오류가 발생하여 내장 정밀 진단 엔진으로 결과를 생성했습니다. ({err})"


def format_diagnosis_txt(diag: dict) -> str:
    """진단 결과 및 3일 미디어 다이어트 처방전을 .txt 파일 다운로드용 문자열로 포맷한다."""
    concern_str = diag["user_concern"].strip() if diag.get("user_concern", "").strip() else "입력 없음"
    lines = [
        "==========================================================",
        "디지털 도파민 밸런스 연구소 - AI 도파민 진단 및 처방전",
        "==========================================================",
        f"진단 일시 (KST): {diag['diagnosed_at']}",
        f"비교 기준 집단: {diag['target_group']} ({diag['peer_stats']['연도']}년 기준 과의존 위험군 {diag['peer_stats']['과의존위험군_비율']:.1f}%)",
        f"일평균 숏폼 시청 시간: {diag['watch_hours']:.1f}시간 (연간 {diag['annual_hours']:,.0f}시간 / 약 {diag['annual_days']:.1f}일)",
        f"주 시청 상황: {', '.join(diag['situations']) if diag['situations'] else '선택 없음'}",
        f"사용자 이용 고민: {concern_str}",
        "",
        "[자가 평가 결과]",
        f"- 조절실패: {diag['q_labels'][0]}",
        f"- 현저성: {diag['q_labels'][1]}",
        f"- 문제적 결과: {diag['q_labels'][2]}",
        "",
        f"[종합 진단] {diag['total_score']}점 / 100점 ({diag['risk_level']}) - {diag['source']}",
        "",
        "[이용 습관 및 두뇌 피로도 분석]",
        diag["habit_analysis"],
        "",
        "[시청 환경 및 알고리즘 노출 분석]",
        diag["env_analysis"],
        "",
        "[맞춤형 3일 단계별 디지털 디톡스 실천 처방전]",
    ]
    for step in diag["prescription"]:
        lines.append(f"- {step.get('일차', '')} | 목표: {step.get('핵심 목표', '')}")
        lines.append(f"  실천: {step.get('실천 가이드', '')}")
    lines.append("==========================================================")
    return "\n".join(lines)


def render_tab_diagnosis(api_key: str) -> None:
    """탭 3: 자가진단 입력, 기회비용 환산기, 2트랙 원인 분석, 공공데이터 비교 차트 및 처방 다운로드를 출력한다."""
    st.header("🩺 AI 도파민 진단 및 맞춤 처방")

    df = st.session_state.get("df", pd.DataFrame())
    if df.empty:
        render_upload_guide_card(
            "KOSIS 통계 CSV 파일을 먼저 업로드해 주세요",
            "좌측 사이드바에서 KOSIS 통계 CSV 파일을 업로드하시면 또래 집단 국가통계 비교 기반의 "
            "AI 도파민 진단, 기회비용 환산기 및 맞춤형 3일 처방전 기능이 활성화됩니다.",
        )
        return

    st.write("나의 실제 숏폼 시청 습관, 과의존 3대 핵심 요인, 그리고 현재 고민을 입력해 보세요.")

    preferred_targets = ["대학생", "20대", "청소년(만10~19세)", "30대", "40대", "50대", "사무직"]
    available_targets = df["대상집단"].unique().tolist()
    target_options = [t for t in preferred_targets if t in available_targets]
    for extra in available_targets:
        if extra not in target_options:
            target_options.append(extra)

    # 2열 카드 레이아웃 자가진단 입력 영역
    in_col1, in_col2 = st.columns(2)
    with in_col1:
        st.markdown("#### 📌 기본 이용 정보")
        target_group = st.selectbox("1. 비교 기준 집단 선택", target_options)
        watch_hours = st.slider(
            "2. 하루 평균 숏폼 시청 시간 (시간)",
            min_value=0.0,
            max_value=10.0,
            value=3.0,
            step=0.5,
        )
        situations = st.multiselect(
            "3. 주 시청 상황 (중복 선택 가능)",
            [
                "취침 직전 침대에서",
                "공부·과제 시작 전 미루기용",
                "대중교통 이동 중",
                "식사·휴식 시간",
                "특별한 이유 없이 습관적으로",
            ],
            default=["취침 직전 침대에서"],
        )

    with in_col2:
        st.markdown("#### 📋 과의존 3대 요인 자가 평가")
        score_options = ["자주 그렇다(3점)", "가끔 그렇다(2점)", "전혀 아니다(1점)"]
        score_map = {"자주 그렇다(3점)": 3, "가끔 그렇다(2점)": 2, "전혀 아니다(1점)": 1}

        q1 = st.radio("① [조절실패] 목표한 시간보다 항상 더 오래 본다", score_options, horizontal=True)
        q2 = st.radio(
            "② [현저성] 다른 일을 할 때도 스마트폰이나 숏폼이 자주 떠오른다",
            score_options,
            horizontal=True,
        )
        q3 = st.radio(
            "③ [문제적 결과] 수면 부족이나 학업·업무 집중 저하를 겪고 있다",
            score_options,
            horizontal=True,
        )

    user_concern = st.text_area(
        "5. 현재 가장 고치고 싶은 스마트폰·숏폼 이용 고민을 적어주세요 (선택)",
        placeholder="예: 시험 기간인데도 새벽 2시까지 침대에서 릴스를 보다가 다음 날 수업에 지각하는 일이 반복돼요.",
    )

    if st.button("🚀 AI 정밀 진단 및 맞춤 처방 받기", type="primary", use_container_width=True):
        q_labels = (q1, q2, q3)
        q_scores = (score_map[q1], score_map[q2], score_map[q3])
        peer_stats = get_peer_latest_stats(df, target_group)

        with st.spinner("국가 통계 비교 및 개인 맞춤형 정밀 진단 리포트를 생성하고 있습니다..."):
            diag_result, api_notice = call_ai_diagnosis_api(
                api_key=api_key,
                target_group=target_group,
                watch_hours=watch_hours,
                situations=situations,
                q_labels=q_labels,
                q_scores=q_scores,
                user_concern=user_concern,
                peer_stats=peer_stats,
            )

        annual_hours = round(watch_hours * 365.0, 1)
        annual_days = round(annual_hours / 24.0, 1)
        book_count = int(round(annual_hours / 6.0))

        # 한국 표준시(KST)로 진단 일시 기록 및 탭 4 연동을 위해 session_state.diagnosis에 저장
        st.session_state.diagnosis = {
            **diag_result,
            "api_notice": api_notice,
            "diagnosed_at": datetime.datetime.now(KST).strftime("%Y-%m-%d %H:%M (KST)"),
            "target_group": target_group,
            "watch_hours": watch_hours,
            "situations": situations,
            "q_labels": q_labels,
            "q_scores": q_scores,
            "user_concern": user_concern,
            "annual_hours": annual_hours,
            "annual_days": annual_days,
            "book_count": book_count,
            "peer_stats": peer_stats,
        }

    # 반드시 버튼 클릭 이후(st.session_state.diagnosis 존재 시)에만 결과 표시
    diag = st.session_state.get("diagnosis")
    if diag is None:
        return

    st.markdown("---")
    if diag.get("api_notice"):
        st.info(diag["api_notice"])

    # (1) 충격 체감 카드 - 나의 1년 숏폼 기회비용 환산기
    st.subheader("⏳ 나의 1년 숏폼 기회비용 환산기")
    oc1, oc2, oc3 = st.columns(3)
    with oc1:
        st.metric(
            "연간 숏폼 총 소비 시간",
            f"{diag['annual_hours']:,.0f}시간",
            f"24시간 기준 약 {diag['annual_days']:.1f}일 치",
            delta_color="inverse",
        )
    with oc2:
        st.metric(
            "독서 환산 기회비용",
            f"책 {diag['book_count']:,}권 분량",
            "1권당 평균 6시간 완독 기준",
            delta_color="off",
        )
    with oc3:
        p_stats = diag["peer_stats"]
        st.metric(
            f"{p_stats['연도']}년 [{diag['target_group']}] 과의존 비율",
            f"{p_stats['과의존위험군_비율']:.1f}%",
            f"고위험군 {p_stats['고위험군_비율']:.1f}% 포함",
            delta_color="off",
        )

    # (2) 종합 위험도 점수, 컬러 배지, 게이지 바 (물결표 취소선 방지를 위해 하이픈 '-' 사용)
    st.subheader("📊 종합 도파민 과의존 위험도 평가")
    score_col1, score_col2 = st.columns([1, 2])
    with score_col1:
        st.metric("종합 위험도 점수", f"{diag['total_score']}점 / 100점")
        st.markdown(
            f'<span class="risk-badge {diag["badge_class"]}">{diag["risk_level"]}</span>',
            unsafe_allow_html=True,
        )
        st.caption(f"분석 엔진: {diag['source']}")
    with score_col2:
        st.write("**위험도 게이지**")
        st.progress(min(max(diag["total_score"] / 100.0, 0.0), 1.0))
        st.caption("0-39점: 안정 단계 | 40-69점: 잠재적 위험 단계 | 70-100점: 고위험 주의 단계")

    # (3) 2트랙 정밀 원인 분석 카드 & 3일 단계별 디지털 디톡스 실천 처방전
    st.subheader("🔬 2트랙 정밀 원인 분석")
    a_col1, a_col2 = st.columns(2)
    with a_col1:
        st.markdown(
            f"""
            <div class="info-card">
                <h4>🧠 [이용 습관 및 두뇌 피로도 분석]</h4>
                <p>{diag['habit_analysis']}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with a_col2:
        st.markdown(
            f"""
            <div class="info-card">
                <h4>📲 [시청 환경 및 알고리즘 노출 분석]</h4>
                <p>{diag['env_analysis']}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.subheader("💊 맞춤형 3일 단계별 디지털 디톡스 실천 처방전")
    st.table(pd.DataFrame(diag["prescription"]))

    # (4) 공공데이터 비교 시각화 (x축 가로 라벨, 막대 두께 55, 상단 수치 텍스트 레이어 추가)
    st.subheader(f"📉 [{diag['target_group']}] 집단 내 위험군 분포 현황 ({diag['peer_stats']['연도']}년 기준)")
    dist_df = pd.DataFrame(
        [
            {"구분": "일반사용자군", "비율": diag["peer_stats"]["일반사용자군_비율"]},
            {"구분": "잠재적위험군", "비율": diag["peer_stats"]["잠재적위험군_비율"]},
            {"구분": "고위험군", "비율": diag["peer_stats"]["고위험군_비율"]},
        ]
    )
    dist_df["라벨"] = dist_df["비율"].apply(lambda v: f"{v:.1f}%")

    base_dist = alt.Chart(dist_df).encode(
        x=alt.X(
            "구분:N",
            sort=["일반사용자군", "잠재적위험군", "고위험군"],
            title="위험군 분류",
            axis=alt.Axis(labelAngle=0),
        ),
        y=alt.Y("비율:Q", title="비율 (%)", scale=alt.Scale(domain=[0, 105])),
    )
    dist_bars = base_dist.mark_bar(size=55, cornerRadiusTopLeft=5, cornerRadiusTopRight=5).encode(
        color=alt.Color(
            "구분:N",
            legend=None,
            scale=alt.Scale(
                domain=["일반사용자군", "잠재적위험군", "고위험군"],
                range=["#16a34a", "#f59e0b", "#dc2626"],
            ),
        ),
        tooltip=["구분", alt.Tooltip("비율:Q", title="비율(%)", format=".1f")],
    )
    dist_labels = base_dist.mark_text(
        dy=-8, fontSize=13, fontWeight="bold", color="#1e293b"
    ).encode(text="라벨:N")

    st.altair_chart((dist_bars + dist_labels).properties(height=300), use_container_width=True)

    txt_content = format_diagnosis_txt(diag)
    st.download_button(
        label="📥 진단 결과 및 3일 처방전 텍스트 파일 다운로드 (.txt)",
        data=txt_content,
        file_name="digital_detox_prescription.txt",
        mime="text/plain",
        use_container_width=True,
    )


# ==============================================================================
# 6. 탭 4: 실전 솔루션 및 기관 연계 함수
# ==============================================================================
def build_ics_calendar(start_date: datetime.date, start_time: datetime.time, duration_days: int) -> str:
    """스마트폰·PC 캘린더에 등록 가능한 표준 iCalendar(.ics) 반복 일정 문자열을 생성한다."""
    dt_start = datetime.datetime.combine(start_date, start_time)
    dt_end = dt_start + datetime.timedelta(minutes=30)
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    uid = f"dopamine-detox-{start_date.strftime('%Y%m%d')}-{start_time.strftime('%H%M')}@dopaminelab.kr"

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Digital Dopamine Balance Lab//KR",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VTIMEZONE",
        "TZID:Asia/Seoul",
        "BEGIN:STANDARD",
        "DTSTART:19700101T000000",
        "TZOFFSETFROM:+0900",
        "TZOFFSETTO:+0900",
        "TZNAME:KST",
        "END:STANDARD",
        "END:VTIMEZONE",
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{now_utc}",
        f"DTSTART;TZID=Asia/Seoul:{dt_start.strftime('%Y%m%dT%H%M%S')}",
        f"DTEND;TZID=Asia/Seoul:{dt_end.strftime('%Y%m%dT%H%M%S')}",
        f"RRULE:FREQ=DAILY;COUNT={duration_days}",
        "SUMMARY:[디지털 디톡스] 숏폼 로그아웃 및 수면 준비 시간",
        "DESCRIPTION:디지털 도파민 밸런스 연구소 맞춤 실천 알림입니다. 스마트폰을 침대 밖 충전기에 두고 30분간 눈과 두뇌를 쉬게 해주세요.",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        "DESCRIPTION:잠시 후 숏폼 로그아웃 시간입니다! 화면을 흑백 모드로 전환하세요.",
        "TRIGGER:-PT10M",
        "END:VALARM",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(lines)


def build_counseling_summary_sheet(diag: dict) -> str:
    """대학 학생상담센터·스마트쉼센터 제출용 초진 상담 요약 시트 텍스트를 생성한다 (KST 기준)."""
    concern_str = diag["user_concern"].strip() if diag.get("user_concern", "").strip() else "별도 입력 없음"
    return "\n".join(
        [
            "==========================================================",
            "[초진 상담용 자가진단 요약 시트]",
            "발행: 디지털 도파민 밸런스 연구소",
            "==========================================================",
            f"1. 작성 일시: {diag['diagnosed_at']}",
            f"2. 비교 기준 집단: {diag['target_group']} ({diag['peer_stats']['연도']}년 국가통계 위험군 비율 {diag['peer_stats']['과의존위험군_비율']:.1f}%)",
            f"3. 일평균 숏폼 시청량: {diag['watch_hours']:.1f}시간 (연 환산 {diag['annual_hours']:,.0f}시간)",
            f"4. 주요 시청 상황: {', '.join(diag['situations']) if diag['situations'] else '해당 없음'}",
            f"5. 내담자 호소 고민: {concern_str}",
            "6. 과의존 핵심 3요인 응답:",
            f"   - 조절실패: {diag['q_labels'][0]}",
            f"   - 현저성: {diag['q_labels'][1]}",
            f"   - 문제적 결과: {diag['q_labels'][2]}",
            f"7. 종합 위험도 점수 및 등급: {diag['total_score']}점 / 100점 ({diag['risk_level']})",
            "8. 주요 호소 및 행동 분석 요약:",
            f"   - [습관/피로] {diag['habit_analysis']}",
            f"   - [환경/알고리즘] {diag['env_analysis']}",
            "==========================================================",
        ]
    )


def render_tab_solutions() -> None:
    """탭 4: 4대 디지털 디톡스 가이드, .ics 캘린더 알람 생성기, 공공기관 연계, 초진 상담 리포트를 출력한다."""
    st.header("🛡️ 실전 솔루션 및 전문 기관 연계")

    # 섹션 1: 과학적 근거 기반 4대 디지털 디톡스 실천 가이드 (2x2 카드)
    st.subheader("1️⃣ 과학적 근거 기반 4대 디지털 디톡스 실천 가이드")
    r1_c1, r1_c2 = st.columns(2)
    with r1_c1:
        st.markdown(
            """
            <div class="info-card">
                <h4>🎨 1. 시각적 보상 차단 (흑백 모드 설정)</h4>
                <p>
                    화려한 원색 썸네일과 붉은 알림 배지는 시각 피질을 자극해 도파민 분비를 촉발합니다.
                    화면 채도를 제거하면 콘텐츠의 시각적 유혹이 급감하여 시청 지속 시간이 자연스럽게 줄어듭니다.
                </p>
                <ul>
                    <li><strong>iOS:</strong> 설정 &gt; 손쉬운 사용 &gt; 디스플레이 및 텍스트 크기 &gt; 색상 필터 &gt; 흑백</li>
                    <li><strong>Android:</strong> 설정 &gt; 디지털 웰빙 &gt; 취침 시간 모드(흑백) 또는 색상 보정</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with r1_c2:
        st.markdown(
            """
            <div class="info-card">
                <h4>🚧 2. 물리적 마찰(Friction) 설계</h4>
                <p>
                    의지력만으로 습관을 이기기는 어렵습니다. 앱 실행까지 거치는 단계를 늘려
                    무의식적 실행과 자동 시청의 연결 고리를 물리적으로 끊어내는 전략입니다.
                </p>
                <ul>
                    <li>숏폼 앱을 홈 화면에서 제거하여 검색 통해서만 열도록 배치</li>
                    <li>앱 내 '피드 자동 재생' 기능 비활성화 및 알림 전체 끄기</li>
                    <li>취침 시 스마트폰 충전기를 침대 반경 2m 이상 떨어뜨려 배치</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    r2_c1, r2_c2 = st.columns(2)
    with r2_c1:
        st.markdown(
            """
            <div class="info-card">
                <h4>🌙 3. 수면 위생 및 생체리듬 회복</h4>
                <p>
                    야간 블루라이트와 각성 자극은 수면 호르몬인 멜라토닌 분비를 지연시켜 깊은 잠을 방해합니다.
                    수면 전후 스마트폰 경계선을 세우면 다음 날의 집중력과 감정 조절력이 빠르게 회복됩니다.
                </p>
                <ul>
                    <li>취침 1시간 전 블루라이트 차단 필터 켜기 및 기기 취침 모드 전환</li>
                    <li>기상 직후 30분간 스마트폰 확인 금지(물 마시기·스트레칭 우선)</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with r2_c2:
        st.markdown(
            """
            <div class="info-card">
                <h4>🌿 4. 건강한 저자극 도파민 대체 활동</h4>
                <p>
                    숏폼을 멈췄을 때 느껴지는 공허함과 지루함을 버티려면,
                    5분 이내에 즉시 전환할 수 있는 안전하고 건강한 저자극 활동 목록을 미리 정해두어야 합니다.
                </p>
                <ul>
                    <li>5-10분 가벼운 야외 산책 및 목·어깨 이완 스트레칭</li>
                    <li>스마트폰 대신 손에 잡히는 종이책이나 메모지·펜 가까이 두기</li>
                    <li>4초 들이마시고 6초 내쉬는 복식 호흡 명상으로 교감신경 안정화</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 섹션 2: [실제 기기 연동] 스마트폰 캘린더 디톡스 알람(.ics) 생성기
    st.markdown("---")
    st.subheader("2️⃣ [실제 기기 연동] 스마트폰 캘린더 디톡스 알람 (.ics) 생성기")
    st.write("설정한 시각에 매일 울리는 디톡스 알람 일정을 구글·애플·삼성 캘린더에 직접 등록해 보세요.")

    ics_c1, ics_c2, ics_c3 = st.columns(3)
    with ics_c1:
        detox_start = st.date_input("디톡스 시작 날짜", value=datetime.datetime.now(KST).date())
    with ics_c2:
        detox_time = st.time_input("매일 밤 숏폼 로그아웃 시작 시각", value=datetime.time(23, 0))
    with ics_c3:
        detox_days = st.selectbox("실천 기간 선택", [3, 7, 14], format_func=lambda d: f"{d}일 집중 챌린지")

    ics_payload = build_ics_calendar(detox_start, detox_time, detox_days)
    st.download_button(
        label="📅 내 스마트폰·PC 캘린더에 디톡스 일정 등록하기 (.ics 다운로드)",
        data=ics_payload,
        file_name=f"digital_detox_{detox_days}days.ics",
        mime="text/calendar",
        use_container_width=True,
    )

    # 섹션 3: [실제 공공기관 연계] 국가 공인 전문 상담 및 치유 기관 다이렉트 연결 (동일 높이 카드 정렬)
    st.markdown("---")
    st.subheader("3️⃣ [실제 공공기관 연계] 국가 공인 전문 상담 및 치유 기관")
    org1, org2, org3 = st.columns(3)
    with org1:
        st.markdown(
            """
            <div class="org-card">
                <div>
                    <h4>🏛️ NIA 스마트쉼센터</h4>
                    <p>
                        과학기술정보통신부 산하 한국지능정보사회진흥원(NIA)이 운영하는
                        전국 18개 스마트폰 과의존 전문 무료 상담·가정방문 상담 기관입니다.
                    </p>
                </div>
                <p><strong>대표 상담전화:</strong> 1599-0075</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.link_button("🔗 스마트쉼센터 공식 홈페이지 이동", "https://www.iapc.or.kr", use_container_width=True)

    with org2:
        st.markdown(
            """
            <div class="org-card">
                <div>
                    <h4>💬 청소년·청년 상담채널 (청소년상담1388)</h4>
                    <p>
                        한국청소년상담복지개발원에서 운영하는 24시간 실시간 온라인 채팅·문자 및
                        무료 전화 상담 통합 포털입니다.
                    </p>
                </div>
                <p><strong>상담전화:</strong> 국번없이 1388</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.link_button("🔗 청소년상담1388 공식 포털 이동", "https://www.1388.go.kr", use_container_width=True)

    with org3:
        st.markdown(
            """
            <div class="org-card">
                <div>
                    <h4>🏥 국가정신건강정보포털</h4>
                    <p>
                        국립정신건강센터가 제공하는 수면 장애·불안·스트레스 자가검진 정보 및
                        위기 상담 지원 공식 포털입니다.
                    </p>
                </div>
                <p><strong>정신건강 위기상담:</strong> 1577-0199</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.link_button("🔗 국가정신건강정보포털 이동", "https://www.mentalhealth.go.kr", use_container_width=True)

    # 섹션 4: [진단 데이터 실시간 연동] 사전 상담 요약 리포트 자동 생성 및 서비스 확장 모델
    st.markdown("---")
    st.subheader("4️⃣ [진단 데이터 실시간 연동] 상담 기관 방문용 '사전 상담 요약 리포트'")
    diag = st.session_state.get("diagnosis")
    if diag is None:
        st.info(
            "💡 아직 탭 3에서 자가진단을 완료하지 않으셨습니다. "
            "[3. AI 도파민 진단 및 처방] 탭에서 진단을 완료하시면 대학 학생상담센터나 스마트쉼센터에 "
            "바로 제출할 수 있는 '초진 상담용 자가진단 요약 시트'가 이곳에 자동 생성됩니다."
        )
    else:
        concern_display = (
            diag["user_concern"].strip()
            if diag.get("user_concern", "").strip()
            else "별도 입력 없음"
        )
        st.markdown(
            f"""
            <div class="report-sheet">
                <h4 style="margin-top:0; color:#1e3a8a;">📄 초진 상담용 자가진단 요약 시트</h4>
                <p><strong>작성 일시:</strong> {diag['diagnosed_at']} &nbsp;|&nbsp;
                   <strong>비교 기준 집단:</strong> {diag['target_group']} ({diag['peer_stats']['연도']}년 국가통계 위험군 {diag['peer_stats']['과의존위험군_비율']:.1f}%)</p>
                <p><strong>일평균 숏폼 시청량:</strong> {diag['watch_hours']:.1f}시간 (연 환산 {diag['annual_hours']:,.0f}시간) &nbsp;|&nbsp;
                   <strong>주 시청 상황:</strong> {', '.join(diag['situations']) if diag['situations'] else '선택 없음'}</p>
                <p><strong>내담자 호소 고민:</strong> {concern_display}</p>
                <p><strong>과의존 3대 요인 응답:</strong> 조절실패({diag['q_labels'][0]}) / 현저성({diag['q_labels'][1]}) / 문제적 결과({diag['q_labels'][2]})</p>
                <p><strong>종합 판정:</strong> {diag['total_score']}점 / 100점 &nbsp;
                   <span class="risk-badge {diag['badge_class']}">{diag['risk_level']}</span></p>
                <hr/>
                <p><strong>[이용 습관 및 두뇌 피로도 소견]</strong><br/>{diag['habit_analysis']}</p>
                <p><strong>[시청 환경 및 알고리즘 노출 소견]</strong><br/>{diag['env_analysis']}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        summary_txt = build_counseling_summary_sheet(diag)
        st.download_button(
            label="📥 초진 상담용 요약 시트 다운로드 (.txt)",
            data=summary_txt,
            file_name="counseling_summary_sheet.txt",
            mime="text/plain",
            use_container_width=True,
        )

    with st.expander("🚀 플랫폼 향후 확장 방안 및 기대 효과 보기"):
        expansion_df = pd.DataFrame(
            [
                {
                    "확장 모델": "1. 대학 비교과 도파민 디톡스 챌린지 시스템",
                    "구현 방향": "대학 학생상담센터 및 비교과 포털과 연계해 학기 초 신입생 자가진단, 3일-14일 그룹 디톡스 챌린지, 마일리지 부여 운영",
                    "기대 효과": "고위험군 대학생 조기 발굴 및 또래 집단 기반의 지속적인 자기조절 습관 형성",
                },
                {
                    "확장 모델": "2. 스마트폰 스크린타임 API 연동 자동 코칭",
                    "구현 방향": "Android 디지털 웰빙·iOS 스크린타임 실제 사용 로그를 연동해 자가 보고 오차를 없애고 야간 과다 사용 시 실시간 알림 제공",
                    "기대 효과": "객관적 행동 데이터 기반의 정밀 코칭 및 취침 전 수면 지연 즉각 예방",
                },
                {
                    "확장 모델": "3. 중·고교 디지털 미디어 리터러시 실습 교구 활용",
                    "구현 방향": "청소년 대상 정보·진로 수업에서 국가 실태조사 데이터 탐색과 본인의 기회비용 환산 체험을 결합한 참여형 워크숍 교구로 배포",
                    "기대 효과": "알고리즘 추천 원리에 대한 비판적 이해 증진 및 능동적 미디어 소비 역량 강화",
                },
            ]
        )
        st.table(expansion_df)


# ==============================================================================
# 7. 메인 애플리케이션 진입점
# ==============================================================================
def main() -> None:
    """디지털 도파민 밸런스 연구소 Streamlit 애플리케이션을 실행한다."""
    st.set_page_config(page_title="디지털 도파민 밸런스 연구소", layout="wide")
    apply_custom_css()

    # 세션 상태 초기화 (탭 이동 시 데이터 및 진단 결과 유지)
    if "df" not in st.session_state:
        st.session_state.df = pd.DataFrame()
    if "raw_text" not in st.session_state:
        st.session_state.raw_text = ""
    if "diagnosis" not in st.session_state:
        st.session_state.diagnosis = None

    st.title("⚡ 디지털 도파민 밸런스 연구소: 숏폼 과의존 진단 및 디톡스 플랫폼")
    api_key = render_sidebar()

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "1. 서비스 소개 및 현황",
            "2. 국가 통계 데이터 분석",
            "3. AI 도파민 진단 및 처방",
            "4. 실전 솔루션 및 기관 연계",
        ]
    )

    with tab1:
        render_tab_overview()
    with tab2:
        render_tab_statistics()
    with tab3:
        render_tab_diagnosis(api_key)
    with tab4:
        render_tab_solutions()


if __name__ == "__main__":
    main()
