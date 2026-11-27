"""Shared identity graph for every page that describes Uri and the podcast."""


def entity_graph(profile, links, base):
    base = base.rstrip("/") + "/"
    person_id, podcast_id = base + "#person", base + "#podcast"
    graph = [
        {"@type": "ProfilePage", "@id": base + "about.html#profile", "url": base + "about.html",
         "mainEntity": {"@id": person_id}},
        {"@type": "Person", "@id": person_id, "name": profile["name_he"], "alternateName": profile["name_en"],
         "description": profile["short_he"], "email": links["email"],
         "affiliation": {"@type": "Organization", "name": profile["affiliation_name_he"],
                         "alternateName": profile["affiliation_name_en"]},
         "sameAs": [links["linkedin"], links["tiktok"]]},
        {"@type": "PodcastSeries", "@id": podcast_id, "name": profile["brand"], "inLanguage": "he",
         "url": base + "intimacy.html", "description": profile["tagline"], "creator": {"@id": person_id}},
    ]
    if links.get("podcast_verified") is True:
        graph[-1]["sameAs"] = [links[key] for key in ("youtube", "spotify", "apple")]
    return graph
