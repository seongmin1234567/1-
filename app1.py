import io
import json
import requests
import altair as alt
import pandas as pd
import streamlit as st

# 필수 데이터 컬럼 목록 정의
REQUIRED_COLUMNS = ["연도", "연령대", "과의존위험군_비율", "숏폼이용률", "일평균시청시간"]


def create_sample_data() -> pd.DataFrame:
    """2022~2025년 연도별 및 10대~50대 연령대별 통계 샘플 데이터프레임을 생성한다."""
    rows = [
        # 2022년
        {"연도": 2022, "연령대": "10대", "과의존위험군_비율": 40.1, "숏폼이용률": 74.2, "일평균시청시간": 3.4},
        {"연도": 2022, "연령대": "20대", "과의존위험군_비율": 31.8, "숏폼이용률": 68.5, "일평균시청시간": 2.9},
        {"연도": 2022, "연령대": "30대", "과의존위험군_비율": 24.5, "숏폼이용률": 53.1, "일평균시청시간": 2.1},
        {"연도": 2022, "연령대": "40대", "과의존위험군_비율": 18.2, "숏폼이용률": 41.0, "일평균시청시간": 1.6},
        {"연도": 2022, "연령대": "50대", "과의존위험군_비율": 14.7, "숏폼이용률": 32.4, "일평균시청시간": 1.2},
        # 2023년
        {"연도": 2023, "연령대": "10대", "과의존위험군_비율": 41.3, "숏폼이용률": 79.6, "일평균시청시간": 3.7},
        {"연도": 2023, "연령대": "20대", "과의존위험군_비율": 33.4, "숏폼이용률": 74.0, "일평균시청시간": 3.2},
        {"연도": 2023, "연령대": "30대", "과의존위험군_비율": 25.9, "숏폼이용률": 58.7, "일평균시청시간": 2.3},
        {"연도": 2023, "연령대": "40대", "과의존위험군_비율": 19.4, "숏폼이용률": 46.2, "일평균시청시간": 1.8},
        {"연도": 2023, "연령대": "50대", "과의존위험군_비율": 15.8, "숏폼이용률": 37.9, "일평균시청시간": 1.4},
        # 2024년
        {"연도": 2024, "연령대": "10대", "과의존위험군_비율": 42.6, "숏폼이용률": 83.4, "일평균시청시간": 4.0},
        {"연도": 2024, "연령대": "20대", "과의존위험군_비율": 35.1, "숏폼이용률": 78.8, "일평균시청시간": 3.5},
        {"연도": 2024, "연령대": "30대", "과의존위험군_비율": 27.2, "숏폼이용률": 63.5, "일평균시청시간": 2.5},
        {"연도": 2024, "연령대": "40대", "과의존위험군_비율": 20.6, "숏폼이용률": 51.4, "일평균시청시간": 1.9},
        {"연도": 2024, "연령대": "50대", "과의존위험군_비율": 16.9, "숏폼이용률": 42.8, "일평균시청시간": 1.5},
        # 2025년
        {"연도": 2025, "연령대": "10대", "과의존위험군_비율": 43.9, "숏폼이용률": 86.1, "일평균시청시간": 4.2},
        {"연도": 2025, "연령대": "20대", "과의존위험군_비율": 36.7, "숏폼이용률": 82.3, "일평균시청시간": 3.8},
        {"연도": 2025, "연령대": "30대", "과의존위험군_비율": 28.4, "숏폼이용률": 67.2, "일평균시청시간": 2.7},
        {"연도": 2025, "연령대": "40대", "과의존위험군_비율": 21.8, "숏폼이용률": 55.9, "일평균시청시간": 2.1},
        {"연도": 2025, "연령대": "50대", "과의존위험군_비율": 17.5, "숏폼이용률": 46.5, "일평균시청시간": 1.6},
    ]
    return pd.DataFrame(rows)


def decode_csv_bytes(raw_bytes: bytes) -> str:
    """utf-8, cp949, euc-kr 순서로 CSV 바이트를 디코딩하여 한글 깨짐을 방지한다."""
    for encoding in ["utf-8", "cp949", "euc-kr"]:
        try:
            text = raw_bytes.decode(encoding)
            # UTF-8 BOM 문자 제거
            return text.lstrip("\ufeff")
        except UnicodeDecodeError:
            continue
    raise ValueError("지원되지 않는 파일 인코딩입니다. (utf-8, cp949, euc-kr 확인 필요)")


def load_csv_from_text(csv_text: str, start_row: int = 0) -> pd.DataFrame:
    """디코딩된 CSV 텍스트에서 지정한 시작 행부터 DataFrame을 로드한다."""
    df = pd.read_csv(io.StringIO(csv_text), skiprows=start_row)
    # 컬럼명 앞뒤 공백 제거
    df.columns = [str(col).strip() for col in df.columns]
    return df


def validate_required_columns(df: pd.DataFrame) -> list:
    """필수 컬럼 존재 여부를 검사하여 누락된 컬럼 목록을 반환한다."""
    return [col for col in REQUIRED_COLUMNS if col not in df.columns]


def render_sidebar() -> str:
    """좌측 사이드바 UI를 구성하고 데이터 로드 및 API 인증키 입력을 처리한다."""
    with st.sidebar:
        st.header("프로젝트 정보")
        st.write("프로그램명: AI 숏폼 도파민 중독 판독기 및 미디어 다이어트 처방 프로그램")
        st.write("융합 분야: 심리학 + 미디어커뮤니케이션학 + 데이터 분석")
        st.divider()

        st.header("데이터 및 API 설정")
        uploaded_file = st.file_uploader("CSV 파일 업로드", type=["csv"])
        use_sample = st.checkbox("기본 샘플 데이터 사용", value=True)
        api_key = st.text_input("AI API 인증키 (OpenAI 또는 Gemini)", type="password")

        # 데이터 소스 결정 및 session_state 저장
        if uploaded_file is not None:
            try:
                raw_text = decode_csv_bytes(uploaded_file.getvalue())
                st.session_state.raw_text = raw_text
                st.session_state.is_sample = False
                start_row = st.session_state.get("start_row", 0)
                st.session_state.df = load_csv_from_text(raw_text, start_row=start_row)
            except Exception as err:
                st.error(f"파일 읽기 오류: {err}")
                st.session_state.df = pd.DataFrame()
        elif use_sample:
            sample_df = create_sample_data()
            st.session_state.raw_text = sample_df.to_csv(index=False)
            st.session_state.is_sample = True
            start_row = st.session_state.get("start_row", 0)
            st.session_state.df = sample_df.iloc[start_row:].reset_index(drop=True)
        else:
            st.session_state.raw_text = ""
            st.session_state.is_sample = False
            st.session_state.df = pd.DataFrame()

    return api_key


def render_tab_intro() -> None:
    """탭 1: 프로젝트 소개 화면을 출력한다."""
    st.header("프로젝트 소개")
    st.subheader("대학생 숏폼 과의존 문제 제기 및 주제 선정 배경")
    st.write(
        "최근 1분 내외의 짧은 세로형 영상 콘텐츠인 숏폼(유튜브 쇼츠, 인스타그램 릴스, 틱톡 등)의 이용이 "
        "대학생과 청년층을 중심으로 급격히 확산되고 있습니다. 특히 대학생은 높은 학업 스트레스, 불규칙한 생활 패턴, "
        "자기 통제 부담 속에서 즉각적인 쾌감을 제공하는 숏폼에 장시간 노출되기 쉬우며, 이는 수면 부족, 집중력 저하, "
        "학업 및 일상생활 지장으로 이어지는 심각한 과의존 문제를 야기하고 있습니다."
    )
    st.write(
        "본 프로그램은 과학기술정보통신부의 '스마트폰 과의존 실태조사' 기반 공공 데이터를 통해 세대별 숏폼 이용 및 "
        "과의존 추이를 객관적으로 파악하고, 심리학과 미디어커뮤니케이션학의 융합 이론을 적용하여 개인별 숏폼 중독 "
        "위험도를 진단하고 실천 가능한 미디어 다이어트 처방전을 제공하기 위해 개발되었습니다."
    )

    st.subheader("전공 융합 핵심 이론")
    theory_df = pd.DataFrame(
        [
            {
                "전공 영역": "심리학",
                "핵심 이론": "보상 예측 오류 및 도파민 회로",
                "메커니즘 설명": (
                    "예상치 못한 강한 자극이나 흥미로운 영상이 등장할 때 뇌의 보상 회로에서 도파민이 급격히 분비됩니다. "
                    "다음 영상에 대한 기대감이 반복되면서 보상 예측 오류가 발생하고, 스스로 시청을 멈추기 어려운 "
                    "강박적 탐색 행동이 강화됩니다."
                ),
            },
            {
                "전공 영역": "미디어커뮤니케이션학",
                "핵심 이론": "알고리즘 간헐적 강화 및 미디어 수동성",
                "메커니즘 설명": (
                    "개인화 추천 알고리즘은 사용자의 취향에 맞는 영상을 불규칙한 간격으로 배치하여 변동 비율 강화 "
                    "일정(간헐적 강화)을 형성합니다. 무한 스크롤과 자동 재생 인터페이스는 사용자의 능동적 선택권을 "
                    "약화시키고 무의식적인 수동적 수용 상태를 고착화합니다."
                ),
            },
        ]
    )
    st.table(theory_df)


def render_tab_data_analysis() -> None:
    """탭 2: 공공 데이터 분석 화면을 출력한다."""
    st.header("공공 데이터 분석")

    raw_text = st.session_state.get("raw_text", "")
    if not raw_text:
        st.info("좌측 사이드바에서 CSV 파일을 업로드하거나 '기본 샘플 데이터 사용'을 선택해 주세요.")
        return

    # 1. 원본 파일 내용 확인 (접었다 펼 수 있는 구조, 처음 20줄만 표시)
    with st.expander("원본 파일 내용 확인 (처음 20줄)"):
        first_20_lines = "\n".join(raw_text.splitlines()[:20])
        st.text(first_20_lines)

    # 2. 데이터 시작 행 지정 (기본값 0)
    start_row = st.number_input(
        "데이터 시작 행 번호 지정 (기본값 0)",
        min_value=0,
        value=st.session_state.get("start_row", 0),
        step=1,
        key="start_row_input",
    )

    # 시작 행 변경 시 session_state.df 즉시 갱신
    if start_row != st.session_state.get("start_row", 0):
        st.session_state.start_row = int(start_row)
        if st.session_state.get("is_sample", False):
            sample_df = create_sample_data()
            st.session_state.df = sample_df.iloc[int(start_row):].reset_index(drop=True)
        else:
            try:
                st.session_state.df = load_csv_from_text(raw_text, start_row=int(start_row))
            except Exception as err:
                st.error(f"데이터 재로딩 오류: {err}")
                return

    df = st.session_state.get("df", pd.DataFrame())
    if df.empty:
        st.warning("표시할 데이터가 없습니다.")
        return

    # 필수 컬럼 검증
    missing_cols = validate_required_columns(df)
    if missing_cols:
        st.error(f"이 파일에는 {', '.join(missing_cols)}이(가) 없습니다")
        return

    # 숫자형 컬럼 변환
    numeric_cols = ["연도", "과의존위험군_비율", "숏폼이용률", "일평균시청시간"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    st.session_state.df = df

    # 3. 전체 데이터 확인
    st.subheader("전체 데이터 확인")
    col1, col2 = st.columns([1, 3])
    with col1:
        st.metric("총 데이터 건수", f"{len(df)}건")
    with col2:
        st.write(f"컬럼 목록: {', '.join(df.columns.tolist())}")
    st.dataframe(df, use_container_width=True)

    # 4. 연령대별 분석 (빈 값 제외, 정렬, selectbox 변경 시 자동 필터링)
    st.subheader("연령대별 분석")
    age_options = sorted(
        df["연령대"].dropna().astype(str).str.strip().loc[lambda s: s != ""].unique().tolist()
    )
    if age_options:
        selected_age = st.selectbox("연령대 선택", age_options)
        filtered_df = df[df["연령대"].astype(str).str.strip() == selected_age]
        st.dataframe(filtered_df, use_container_width=True)
    else:
        st.warning("유효한 연령대 데이터가 없습니다.")

    # 5. 시각화 1: 연령대별 과의존 위험군 비율 가로 막대그래프 (내림차순 정렬)
    st.subheader("시각화 1: 연령대별 과의존 위험군 비율 (내림차순)")
    bar_df = (
        df.dropna(subset=["연령대", "과의존위험군_비율"])
        .groupby("연령대", as_index=False)["과의존위험군_비율"]
        .mean()
    )
    bar_chart = (
        alt.Chart(bar_df)
        .mark_bar()
        .encode(
            x=alt.X("과의존위험군_비율:Q", title="평균 과의존 위험군 비율 (%)"),
            y=alt.Y("연령대:N", sort="-x", title="연령대"),
            tooltip=["연령대", alt.Tooltip("과의존위험군_비율:Q", format=".1f")],
        )
        .properties(height=300)
    )
    st.altair_chart(bar_chart, use_container_width=True)

    # 6. 시각화 2: 연도별 숏폼 이용률 또는 과의존 위험군 변화 추이 선그래프
    st.subheader("시각화 2: 연도별 변화 추이")
    trend_metric = st.radio(
        "추이 지표 선택",
        ["숏폼이용률", "과의존위험군_비율"],
        horizontal=True,
    )
    line_df = df.dropna(subset=["연도", "연령대", trend_metric]).copy()
    line_df["연도"] = line_df["연도"].astype(int)

    line_chart = (
        alt.Chart(line_df)
        .mark_line(point=True)
        .encode(
            x=alt.X("연도:O", title="연도"),
            y=alt.Y(f"{trend_metric}:Q", title=f"{trend_metric} (%)"),
            color=alt.Color("연령대:N", title="연령대"),
            tooltip=["연도", "연령대", alt.Tooltip(f"{trend_metric}:Q", format=".1f")],
        )
        .properties(height=350)
    )
    st.altair_chart(line_chart, use_container_width=True)


def analyze_rule_based(
    age_group: str,
    watch_hours: float,
    situations: list,
    control_difficulty: str,
) -> dict:
    """API 키가 없거나 호출 실패 시 규칙 기반으로 중독 점수, 원인 분석, 3일 처방전을 생성한다."""
    # 1) 중독 위험도 점수 산정 (100점 만점)
    time_score = min(watch_hours * 7.0, 50.0)
    situation_score = min(len(situations) * 6.0, 25.0)
    difficulty_map = {
        "전혀 그렇지 않다": 0.0,
        "가끔 그렇다": 12.5,
        "자주 그렇다": 25.0,
    }
    difficulty_score = difficulty_map.get(control_difficulty, 0.0)
    total_score = int(round(min(time_score + situation_score + difficulty_score, 100.0)))

    # 위험 단계 분류
    if total_score < 35:
        level = "안전"
    elif total_score < 65:
        level = "주의"
    else:
        level = "위험"

    # 2) 심리학적 원인 분석
    situation_text = ", ".join(situations) if situations else "특정되지 않은 일상 시간"
    if "자기 전" in situations or "습관적 무의식 시청" in situations:
        psych_detail = (
            f"특히 '{situation_text}' 상황에서 반복 시청이 이루어지고 있어, 피로가 누적된 상태에서 "
            "전두엽의 자기 통제력이 약화되고 보상 예측 오류에 의한 도파민 갈망이 극대화되는 경향을 보입니다."
        )
    else:
        psych_detail = (
            f"'{situation_text}' 중 시청하는 습관은 짧은 휴식 보상과 즉각적 자극을 뇌가 학습하게 만들어 "
            "지속적인 집중 유지 시간을 단축시킬 위험이 있습니다."
        )
    psychology_analysis = (
        f"[{age_group} / 일평균 {watch_hours}시간 기준] 숏폼의 빠른 화면 전환과 예측 불가능한 콘텐츠 배치는 "
        "도파민 보상 회로를 과도하게 자극합니다. " + psych_detail
    )

    # 3) 미디어커뮤니케이션학적 원인 분석
    media_analysis = (
        f"시청 중단 어려움 수준이 '{control_difficulty}'로 나타난 것은 개인화 알고리즘이 제공하는 "
        "간헐적 강화(변동 비율 보상)가 효과적으로 작동하고 있음을 시사합니다. 자동 재생 및 무한 스크롤 "
        "인터페이스는 수용자의 비판적 거리두기와 능동적 시청 종료 판단을 방해하여 미디어 수동성을 심화시킵니다."
    )

    # 4) 맞춤형 3일 미디어 다이어트 행동 처방전
    target_hour = max(round(watch_hours * 0.6, 1), 0.5)
    prescription = [
        {
            "일차": "1일차 (환경 차단 및 자극 인지)",
            "실천 내용": (
                f"숏폼 앱의 자동 재생 기능을 비활성화하고, 주요 시청 상황({situation_text})에서 "
                "스마트폰을 물리적으로 1m 이상 떨어진 곳에 배치하여 무의식적 터치를 차단합니다."
            ),
        },
        {
            "일차": "2일차 (시청 총량 제한 및 대체 보상)",
            "실천 내용": (
                f"일일 시청 제한 타이머를 {target_hour}시간으로 설정하고, 숏폼 시청 충동이 들 때마다 "
                "10분간 독서, 스트레칭, 산책 등 저자극 보상 활동으로 주의를 전환합니다."
            ),
        },
        {
            "일차": "3일차 (능동적 미디어 소비 회복)",
            "실천 내용": (
                "알고리즘 추천 피드 시청을 중단하고 목적을 가지고 검색한 긴 호흡의 콘텐츠만 소비하며, "
                "취침 1시간 전에는 기기를 완전히 종료하여 수면 리듬을 회복합니다."
            ),
        },
    ]

    return {
        "score": total_score,
        "level": level,
        "psychology_analysis": psychology_analysis,
        "media_analysis": media_analysis,
        "prescription": prescription,
        "source": "규칙 기반 분석 엔진",
    }


def call_ai_diagnosis(
    api_key: str,
    age_group: str,
    watch_hours: float,
    situations: list,
    control_difficulty: str,
) -> tuple:
    """API 키가 있으면 requests로 AI API를 호출하고, 오류 또는 미입력 시 규칙 기반 분석으로 대체한다."""
    if not api_key or not api_key.strip():
        result = analyze_rule_based(age_group, watch_hours, situations, control_difficulty)
        return result, "API 인증키가 입력되지 않아 내장 규칙 기반 분석으로 결과를 생성했습니다."

    clean_key = api_key.strip()
    situation_text = ", ".join(situations) if situations else "없음"
    prompt = (
        "당신은 심리학과 미디어커뮤니케이션학을 융합한 숏폼 중독 진단 전문가입니다.\n"
        f"- 연령대: {age_group}\n"
        f"- 일평균 숏폼 시청 시간: {watch_hours}시간\n"
        f"- 주로 시청하는 상황: {situation_text}\n"
        f"- 시청 중단 어려움 및 일상 지장 정도: {control_difficulty}\n\n"
        "위 사용자 정보를 분석하여 반드시 아래의 JSON 형식으로만 응답하세요.\n"
        "{\n"
        '  "score": 0에서 100 사이의 정수,\n'
        '  "level": "안전" 또는 "주의" 또는 "위험",\n'
        '  "psychology_analysis": "보상 예측 오류 및 도파민 회로 관점의 분석 (2~3문장)",\n'
        '  "media_analysis": "알고리즘 간헐적 강화 및 미디어 수동성 관점의 분석 (2~3문장)",\n'
        '  "prescription": [\n'
        '    {"일차": "1일차", "실천 내용": "구체적 행동 처방"},\n'
        '    {"일차": "2일차", "실천 내용": "구체적 행동 처방"},\n'
        '    {"일차": "3일차", "실천 내용": "구체적 행동 처방"}\n'
        "  ]\n"
        "}"
    )

    try:
        # Gemini API 키(AIza로 시작)와 OpenAI API 키 구분 처리
        if clean_key.startswith("AIza"):
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.0-flash:generateContent?key={clean_key}"
            )
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json"},
            }
            response = requests.post(url, json=payload, timeout=15)
            response.raise_for_status()
            content = response.json()["candidates"][0]["content"]["parts"][0]["text"]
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
            response = requests.post(url, headers=headers, json=payload, timeout=15)
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]

        parsed = json.loads(content)
        # 필수 응답 필드 검증
        required_keys = ["score", "level", "psychology_analysis", "media_analysis", "prescription"]
        if not all(k in parsed for k in required_keys):
            raise ValueError("AI 응답 형식이 올바르지 않습니다.")
        parsed["source"] = "AI API 맞춤형 분석"
        return parsed, None

    except Exception as err:
        fallback = analyze_rule_based(age_group, watch_hours, situations, control_difficulty)
        notice = f"AI API 호출 중 오류가 발생하여 내장 규칙 기반 분석으로 대체했습니다. (사유: {err})"
        return fallback, notice


def render_tab_diagnosis(api_key: str) -> None:
    """탭 3: AI 중독 판독기 및 처방전 화면을 출력한다."""
    st.header("AI 중독 판독기 및 처방전")
    st.write("자신의 평소 숏폼 시청 습관을 입력한 뒤 분석 버튼을 눌러 주세요.")

    # 사용자 자가진단 입력 항목
    age_group = st.selectbox("1. 본인 연령대 선택", ["10대", "20대", "30대", "40대 이상"])
    watch_hours = st.slider("2. 하루 평균 숏폼 시청 시간 (시간)", 0.0, 10.0, 2.0, step=0.5)
    situations = st.multiselect(
        "3. 주로 시청하는 상황 선택 (중복 선택 가능)",
        ["자기 전", "공부 및 작업 중", "이동 중", "식사 중", "습관적 무의식 시청"],
    )
    control_difficulty = st.radio(
        "4. 시청 중단 어려움 및 일상 지장 정도",
        ["자주 그렇다", "가끔 그렇다", "전혀 그렇지 않다"],
    )

    # 버튼 클릭 후에만 진단 결과 표시
    if st.button("AI 분석 및 처방전 받기"):
        with st.spinner("진단 및 처방전을 생성하고 있습니다..."):
            result, notice = call_ai_diagnosis(
                api_key=api_key,
                age_group=age_group,
                watch_hours=watch_hours,
                situations=situations,
                control_difficulty=control_difficulty,
            )

        if notice:
            st.info(notice)

        st.subheader("진단 결과 요약")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("중독 위험도 점수", f"{result['score']}점 / 100점")
        with col2:
            st.metric("위험 단계", result["level"])
        with col3:
            st.metric("분석 방식", result["source"])

        st.subheader("심리학적 원인 분석")
        st.write(result["psychology_analysis"])

        st.subheader("미디어커뮤니케이션학적 원인 분석")
        st.write(result["media_analysis"])

        st.subheader("맞춤형 3일 미디어 다이어트 행동 처방전")
        prescription_df = pd.DataFrame(result["prescription"])
        st.table(prescription_df)


def render_tab_solution() -> None:
    """탭 4: 솔루션 및 확장성 화면을 출력한다."""
    st.header("솔루션 및 확장성")

    st.subheader("일상 속 디지털 디톡스 실천 수칙")
    detox_df = pd.DataFrame(
        [
            {"실천 영역": "시청 환경 관리", "핵심 수칙": "화면 흑백 모드 전환 및 숏폼 앱 첫 화면에서 제거", "기대 효과": "시각적 유혹 감소 및 무의식적 실행 억제"},
            {"실천 영역": "시간 경계 설정", "핵심 수칙": "앱 일일 사용 시간 타이머 설정 및 취침 1시간 전 기기 분리", "기대 효과": "수면의 질 개선 및 자기 통제력 회복"},
            {"실천 영역": "대체 활동 확보", "핵심 수칙": "대기 시간 중 숏폼 대신 오디오북, 종이책, 가벼운 스트레칭 활용", "기대 효과": "저자극 활동에 대한 보상 민감도 정상화"},
            {"실천 영역": "능동적 소비 훈련", "핵심 수칙": "추천 피드 대신 명확한 목적을 가진 장편 영상 위주 시청", "기대 효과": "알고리즘 의존 탈피 및 문해력 유지"},
        ]
    )
    st.table(detox_df)

    st.subheader("결과 활용 및 서비스 확장 방안")
    with st.expander("1. 대학 학생상담센터 연계"):
        st.write(
            "신입생 오리엔테이션 및 재학생 정신건강 실태조사에 본 진단 모듈을 통합하여, "
            "고위험군 학생을 조기에 선별하고 전문 상담 및 집단 미디어 다이어트 프로그램과 연계합니다."
        )

    with st.expander("2. 스마트폰 디지털 웰빙 앱 연동"):
        st.write(
            "운영체제(Android 디지털 웰빙, iOS 스크린 타임)의 실제 앱 사용 로그 데이터를 연동하여, "
            "자가 보고의 한계를 보완하고 실시간 사용량 기반의 자동 경고 및 맞춤 처방 알림을 제공합니다."
        )

    with st.expander("3. 청소년 미디어 리터러시 교육 도구"):
        st.write(
            "중·고등학교 정보 및 진로 수업에서 학생들이 직접 자신의 숏폼 이용 데이터를 입력해 보고, "
            "추천 알고리즘의 작동 원리와 도파민 보상 메커니즘을 체험적으로 학습하는 교육 교보재로 활용합니다."
        )


def main() -> None:
    """Streamlit 애플리케이션의 메인 진입점이다."""
    st.set_page_config(
        page_title="AI 숏폼 도파민 중독 판독기 및 미디어 다이어트 처방 프로그램",
        layout="wide",
    )

    # session_state 기본값 초기화
    if "df" not in st.session_state:
        st.session_state.df = pd.DataFrame()
    if "start_row" not in st.session_state:
        st.session_state.start_row = 0

    st.title("AI 숏폼 도파민 중독 판독기 및 미디어 다이어트 처방 프로그램")
    api_key = render_sidebar()

    # 4개의 메인 탭 구성
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "1. 프로젝트 소개",
            "2. 공공 데이터 분석",
            "3. AI 중독 판독기 및 처방전",
            "4. 솔루션 및 확장성",
        ]
    )

    with tab1:
        render_tab_intro()
    with tab2:
        render_tab_data_analysis()
    with tab3:
        render_tab_diagnosis(api_key)
    with tab4:
        render_tab_solution()


if __name__ == "__main__":
    main()