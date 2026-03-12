import os
import requests
from requests_oauthlib import OAuth1

_TEMPLATES = {
    "formal":     '{mention} I am writing to formally advise you that I have elected to skip your composition, "{song}". {streak_note}This decision is final. Regards.',
    "apologetic": '{mention} I must sincerely apologise — I skipped "{song}" today. It is not a reflection of your artistry. I am working on my attention span.',
    "passive":    '{mention} I skipped "{song}". No particular reason. Just thought you should know. It\'s fine. Everything\'s fine.',
    "haiku":      '{mention}: "{song}" / skipped at the opening note / sincere apologies',
}

_STREAK_NOTES = [
    (10, "Your Excellency — this is notification #{n}. "),
    (5, "For the {n}th time today, I find myself compelled to write. "),
    (3, "Again. "),
]


def composeTweet(handle, artistName, songName, tone="formal", streak=1):
    mention = handle or artistName
    template = _TEMPLATES.get(tone, _TEMPLATES["formal"])
    streakNote = next((t.format(n=streak) for thresh, t in _STREAK_NOTES if streak >= thresh and tone == "formal"), "")
    base = template.format(mention=mention, song="", streak_note=streakNote)
    song = songName[:280 - len(base) - 3] + "..." if len(songName) > 280 - len(base) else songName
    return template.format(mention=mention, song=song, streak_note=streakNote)


def postTweet(text, accessToken, accessTokenSecret):
    resp = requests.post(
        "https://api.twitter.com/2/tweets",
        json={"text": text},
        auth=OAuth1(os.getenv("TWITTER_API_KEY"), os.getenv("TWITTER_API_SECRET"), accessToken, accessTokenSecret),
    )
    resp.raise_for_status()
    return resp.json()["data"]["id"]


def deleteTweet(tweetId, accessToken, accessTokenSecret):
    requests.delete(
        f"https://api.twitter.com/2/tweets/{tweetId}",
        auth=OAuth1(os.getenv("TWITTER_API_KEY"), os.getenv("TWITTER_API_SECRET"), accessToken, accessTokenSecret),
    ).raise_for_status()
