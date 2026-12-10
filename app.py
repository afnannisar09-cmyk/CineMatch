import streamlit as st
import pandas as pd
import requests
import time
from pathlib import Path
from html import escape
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

st.set_page_config(
    page_title="CineMatch",
    page_icon="🎬",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #09090e;
    color: white;
}
.logo {
    color: #e50914;
    font-size: 42px;
    font-weight: 900;
    letter-spacing: 5px;
}
.hero {
    background: linear-gradient(
        110deg, #510911, #191923, #09090e
    );
    padding: 55px 35px;
    border-radius: 22px;
    border: 1px solid #333;
    margin-bottom: 25px;
}
.hero h1 {
    font-size: 48px;
    color: white;
}
.hero p {
    color: #cccccc;
    font-size: 18px;
}
.poster {
    width: 100%;
    aspect-ratio: 2 / 3;
    object-fit: cover;
    border-radius: 12px;
    background: #222;
}
.placeholder {
    width: 100%;
    aspect-ratio: 2 / 3;
    background: linear-gradient(#421019, #171720);
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 45px;
}
.movie-title {
    font-size: 18px;
    font-weight: bold;
    min-height: 54px;
    margin-top: 10px;
}
.stButton > button {
    background: #e50914;
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_movies():
    data = pd.read_csv(
        Path(__file__).parent / "movies.csv"
    )
    data = data.fillna("")
    return data.reset_index(drop=True)


movies = load_movies()

features = movies.astype(str).agg(" ".join, axis=1)

vectorizer = TfidfVectorizer(stop_words="english")
vectors = vectorizer.fit_transform(features)
similarity = cosine_similarity(vectors)



@st.cache_data(ttl=86400, show_spinner=False)
def fetch_movie_details(title):
    import time

    title = title.strip()

    movie_years = {
        "Dream Girl": 2019,
        "Drishyam": 2015,
        "Interstellar": 2014,
        "Inception": 2010,
        "3 Idiots": 2009,
        "The Dark Knight": 2008,
        "The Dark Knight Rises": 2012,
        "Tenet": 2020,
        "The Batman": 2022
    }

    url = "https://api.themoviedb.org/3/search/movie"

    params = {
        "api_key": st.secrets["TMDB_API_KEY"],
        "query": title,
        "include_adult": "false",
        "language": "en-US"
    }

    if title in movie_years:
        params["year"] = movie_years[title]

    for attempt in range(3):
        try:
            response = requests.get(
                url,
                params=params,
                timeout=15
            )

            response.raise_for_status()
            results = response.json().get("results", [])

            matches = [
                m for m in results
                if m.get("title", "").casefold().removeprefix("the ") == title.casefold().removeprefix("the ")
                and m.get("poster_path")
            ]

            if matches:
                movie = max(
                    matches,
                    key=lambda m: m.get("popularity", 0)
                )

                return {
                    "poster": "https://image.tmdb.org/t/p/w500"
                    + movie["poster_path"],
                    "year": movie.get("release_date", "")[:4],
                    "rating": movie.get("vote_average", 0),
                    "overview": movie.get("overview", "")
                }

        except requests.RequestException:
            pass

        if attempt < 2:
            time.sleep(2 ** attempt)

    raise RuntimeError("Movie details unavailable")


def get_movie_details(title):
    try:
        return fetch_movie_details(title)
    except Exception:
        return {}



def movie_card(index, score=None):

    movie = movies.iloc[index]
    details = get_movie_details(movie["title"])

    with st.container(border=True):

        if details.get("poster"):
            poster = escape(details["poster"], quote=True)

            st.markdown(
                f'<img class="poster" src="{poster}">',
                unsafe_allow_html=True
            )

        else:
            st.markdown(
                '<div class="placeholder">🎬</div>',
                unsafe_allow_html=True
            )

        title = escape(str(movie["title"]))

        st.markdown(
            f'<div class="movie-title">{title}</div>',
            unsafe_allow_html=True
        )

        st.caption(movie["genre"])

        if details:
            st.write(
                f"⭐ {details.get('rating', 0):.1f}/10"
            )
            st.caption(
                f"Release: {details.get('year', 'N/A')}"
            )

            with st.expander("About Movie"):
                st.write(
                    details.get("overview", "Not available")
                )

        if score is not None:
            st.write(f"Match: {score * 100:.1f}%")
            st.progress(float(max(0, min(1, score))))


def show_movies(items):

    for start in range(0, len(items), 5):

        columns = st.columns(5)

        for col, item in zip(
            columns, items[start:start + 5]
        ):
            index, score = item

            with col:
                movie_card(index, score)


st.markdown(
    '<div class="logo">CINEMATCH</div>',
    unsafe_allow_html=True
)

page = st.radio(
    "Navigation",
    ["Home", "Explore Movies", "AI Recommendations"],
    horizontal=True,
    label_visibility="collapsed"
)

st.divider()


if page == "Home":

    st.markdown("""
    <div class="hero">
        <p style="color:#ff4141;letter-spacing:3px;">
            YOUR PERSONAL MOVIE DISCOVERY PLATFORM
        </p>
        <h1>Your next favourite movie awaits.</h1>
        <p>
            Discover movies that match your interests
            with intelligent recommendations.
        </p>
    </div>
    """, unsafe_allow_html=True)

    a, b, c = st.columns(3)

    a.metric("Movies Available", len(movies))
    b.metric("Recommendation Type", "Content-Based")
    c.metric("Access", "Free")

    st.subheader("🔥 Featured Movies")

    items = [
        (i, None)
        for i in range(min(10, len(movies)))
    ]

    show_movies(items)


elif page == "Explore Movies":

    st.title("🍿 Explore Movies")

    search = st.text_input(
        "Search movie",
        placeholder="Enter movie name..."
    )

    genres = sorted(movies["genre"].unique())

    genre = st.selectbox(
        "Select Genre",
        ["All"] + genres
    )

    filtered = movies.copy()

    if search:
        filtered = filtered[
            filtered["title"].str.contains(
                search,
                case=False,
                regex=False
            )
        ]

    if genre != "All":
        filtered = filtered[
            filtered["genre"] == genre
        ]

    st.write(f"{len(filtered)} movies found")

    if filtered.empty:
        st.info("No movies found.")

    else:
        total_pages = (len(filtered) + 9) // 10

        current_page = st.selectbox(
            "Page",
            list(range(1, total_pages + 1))
        )

        start = (current_page - 1) * 10

        items = [
            (i, None)
            for i in filtered.index[start:start + 10]
        ]

        show_movies(items)


elif page == "AI Recommendations":

    st.title("🤖 AI Movie Recommendations")

    st.write(
        "Select a movie you like and discover similar movies."
    )

    selected = st.selectbox(
        "Choose your favourite movie",
        movies["title"].tolist()
    )

    if st.button("Get Recommendations"):

        index = movies[
            movies["title"] == selected
        ].index[0]

        scores = list(enumerate(similarity[index]))

        scores = sorted(
            scores,
            key=lambda x: x[1],
            reverse=True
        )

        recommendations = [
            (i, float(score))
            for i, score in scores
            if i != index and score > 0
        ][:5]

        if recommendations:
            st.success("Recommended movies for you!")
            show_movies(recommendations)
        else:
            st.info("No similar movies found.")


st.divider()

st.caption(
    "CineMatch | AI-Based Movie Recommendation System"
)

st.caption(
    "This product uses the TMDB API but is not "
    "endorsed or certified by TMDB."
)

st.markdown(
    "[Movie data provided by TMDB](https://www.themoviedb.org/)"
)
