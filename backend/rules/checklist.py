COMMON = {
    "deadline": ("Deadline", "What date do you need this finished by?", "Without a date, we cannot plan the work or tell you what fits.", 90),
    "done": ("Definition of done", "How will we decide the work is finished, and how many rounds of changes are included?", "Without this, there is no clear point where the project ends.", 80),
    "budget": ("Budget", "What budget range do you have in mind?", "The budget decides which features are realistic.", 60),
}
CHECKLISTS = {
    "website": {
        "pages": ("Pages", "Which pages do you need?", "The number of pages changes both the price and the time.", 100),
        "features": ("Features", "What should visitors be able to do on the site?", "Features added later can mean rebuilding finished parts.", 95),
        "content_owner": ("Content owner", "Who will provide the text and photos, and by when?", "Late or missing content is a common cause of launch delays.", 92),
        "branding": ("Brand and style", "Do you have a logo, colours, or 2 or 3 websites you like?", "Design work may need to be redone if we guess your style.", 70),
        "hosting": ("Domain and hosting", "Do you already have a domain name and hosting?", "The site cannot go live without them, and they cost extra.", 65),
        **COMMON,
    },
    "app": {
        "platform": ("Platform", "Should the app work on Android, iPhone, or both?", "Supporting both changes the tools, time and price.", 100),
        "features": ("Features", "What are the main things a user should be able to do?", "Features added later can mean rebuilding finished parts.", 95),
        "content_owner": ("Content owner", "Who will provide the text, images and data?", "The app cannot be finished without its content.", 75),
        "branding": ("Brand and style", "Do you have a logo, colours, or apps you like?", "Screens may need to be redone if we guess your style.", 70),
        **COMMON,
    },
    "design": {
        "usage": ("Where it will be used", "Where will this be used: print, social media, website or signboard?", "Size and file type depend on where it is used.", 100),
        "content_owner": ("Text and images", "What exact text and images should it include?", "Changing the text later can change the whole layout.", 92),
        "branding": ("Brand and style", "Do you have brand colours, fonts, or examples you like?", "The design may need to be redone if we guess your style.", 88),
        "formats": ("File formats", "Which file types and sizes do you need?", "Some formats cannot be made from the others afterwards.", 65),
        **COMMON,
    },
    "video": {
        "length": ("Length", "How long should the video be?", "Length decides the script, editing time and price.", 100),
        "content_owner": ("Footage and script", "Who will provide the footage, script and music?", "Editing cannot start without them.", 95),
        "usage": ("Where it will be shown", "Where will it be shown: Instagram, YouTube or an event screen?", "Each place needs a different shape and length.", 85),
        "branding": ("Style", "Can you share 1 or 2 videos with the style you want?", "The edit may need to be redone if we guess the style.", 70),
        **COMMON,
    },
    "event": {
        "venue": ("Venue", "Where will the event take place?", "The venue decides what can be set up.", 100),
        "guests": ("Number of guests", "How many people do you expect?", "Guest count affects almost every cost.", 95),
        "features": ("What we should arrange", "Which parts should we arrange?", "Anything not listed may be left undone on the day.", 90),
        **COMMON,
    },
    "other": {
        "features": ("What should be delivered", "What exactly should we hand over at the end?", "We may build something you did not need.", 100),
        "content_owner": ("Materials", "What will you provide, and by when?", "Work can stop if something we need arrives late.", 85),
        **COMMON,
    },
}

import re
KEY_WORDS = {
    "platform": re.compile(r"\b(?:android|ios|iphone|both platforms|play store|app store)\b", re.I),
    "usage": re.compile(r"\b(?:for )?(?:instagram|facebook|youtube|linkedin|print(?:ing|ed)?|signboard|social media|visiting cards?|business cards?|packaging|t-?shirts?)\b", re.I),
    "formats": re.compile(r"\b(?:png|jpe?g|svg|pdf|psd|ai file|vector|a4|a3|1080 ?[x\u00d7] ?1080)\b", re.I),
    "length": re.compile(r"\b(?:\d+|one|two|three)[- ]?(?:sec(?:ond)?s?|min(?:ute)?s?)\b", re.I),
    "guests": re.compile(r"\b\d+ ?(?:people|guests|persons|attendees|participants)\b", re.I),
    "venue": re.compile(r"\b(?:venue is [^.,\n]{2,40}|at the [^.,\n]{2,40}(?:hall|hotel|auditorium|ground|centre|center))\b", re.I),
}


def checklist(project_type: str) -> dict:
    return CHECKLISTS.get(project_type, CHECKLISTS["other"])
