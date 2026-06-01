from __future__ import annotations

from fact_checker.sources.rss import RssConfig, RssNewsSource


class BBCSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("BBC News", "https://feeds.bbci.co.uk/news/rss.xml", "bbc.com"))


class SkyNewsSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("Sky News", "https://feeds.skynews.com/feeds/rss/world.xml", "skynews.com"))


class APSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("Associated Press", "https://apnews.com/hub/ap-top-news?output=rss", "apnews.com"))


class CNNSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("CNN", "http://rss.cnn.com/rss/edition.rss", "cnn.com"))


class NYTimesSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("The New York Times", "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml", "nytimes.com"))


class GuardianSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("The Guardian", "https://www.theguardian.com/world/rss", "theguardian.com"))


class AlJazeeraSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml", "aljazeera.com"))


class NPRSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("NPR", "https://feeds.npr.org/1001/rss.xml", "npr.org"))


class DWSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("DW", "https://rss.dw.com/xml/rss-en-all", "dw.com"))


class France24Source(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("France 24", "https://www.france24.com/en/rss", "france24.com"))


class EuronewsSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("Euronews", "https://www.euronews.com/rss?level=theme&name=news", "euronews.com"))


class PoliticoSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("Politico", "https://rss.politico.com/politics-news.xml", "politico.com"))


class CBSNewsSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("CBS News", "https://www.cbsnews.com/latest/rss/main", "cbsnews.com"))


class ABCNewsSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("ABC News", "https://abcnews.go.com/abcnews/topstories", "abcnews.go.com"))


class NBCNewsSource(RssNewsSource):
    def __init__(self) -> None:
        super().__init__(RssConfig("NBC News", "https://feeds.nbcnews.com/nbcnews/public/news", "nbcnews.com"))


def get_sources() -> list[RssNewsSource]:
    return [
        BBCSource(),
        SkyNewsSource(),
        APSource(),
        CNNSource(),
        NYTimesSource(),
        GuardianSource(),
        AlJazeeraSource(),
        NPRSource(),
        DWSource(),
        France24Source(),
        EuronewsSource(),
        PoliticoSource(),
        CBSNewsSource(),
        ABCNewsSource(),
        NBCNewsSource(),
    ]
