import re

R = lambda p: re.compile(p, re.I)

CONCEPTS = {
    "website": ("Website", "deliverable", "", R(r"\b(?:web ?site|web ?page|site|landing page|web ?app)\b")),
    "mobile_app": ("Mobile app", "deliverable", "", R(r"\b(?:(?:mobile|android|ios|iphone|phone) app(?:lication)?|app)\b")),
    "logo": ("Logo", "deliverable", "", R(r"\blogos?\b")),
    "video": ("Video", "deliverable", "", R(r"\b(?:promo |intro |product )?(?:video|reel|animation)s?\b")),
    "poster": ("Poster or flyer", "deliverable", "", R(r"\b(?:posters?|flyers?|banners?|brochures?)\b")),
    "colours": ("Colours", "style", "branding", R(r"\b(?:brand )?colou?rs?(?: scheme| theme)?\b")),
    "home_page": ("Home page", "feature", "pages", R(r"\bhome ?page\b")),
    "about_page": ("About page", "feature", "pages", R(r"\babout(?: us)? page\b")),
    "menu_page": ("Menu page", "feature", "pages", R(r"\bmenu(?: page)?\b")),
    "services_page": ("Services page", "feature", "pages", R(r"\bservices? page\b")),
    "contact_page": ("Contact page", "feature", "pages", R(r"\bcontact(?: us)? page\b")),
    "contact_form": ("Contact form", "feature", "features", R(r"\b(?:contact|enquiry|inquiry|feedback) form\b")),
    "gallery": ("Gallery", "feature", "features", R(r"\b(?:photo |image )?gallery\b")),
    "blog": ("Blog", "feature", "features", R(r"\bblogs?\b")),
    "shop": ("Online shop", "feature", "features", R(r"\b(?:online (?:shop|store|ordering|orders?)|e-?commerce|shopping cart|cart|web ?shop)\b|(?<=with )shop\b|(?<=with a )shop\b|(?<=add a )shop\b|(?<=and a )shop\b")),
    "payments": ("Online payments", "feature", "features", R(r"\b(?:(?:online |upi |card )?payments?(?: gateway)?|razorpay|stripe|checkout)\b")),
    "login": ("Login", "feature", "features", R(r"\b(?:log ?in|sign ?in|sign ?up|user accounts?|customer accounts?|registration)\b")),
    "booking": ("Booking", "feature", "features", R(r"\b(?:(?:online |table |appointment )?booking(?: system| form)?|reservations?|appointments?)\b")),
    "admin": ("Admin panel", "feature", "features", R(r"\b(?:admin(?: panel| page| dashboard)?|cms)\b")),
    "dashboard": ("Dashboard", "feature", "features", R(r"\b(?:customer |user )?dashboard\b")),
    "search": ("Search", "feature", "features", R(r"\bsearch(?: bar| box| option)?\b")),
    "map": ("Map", "feature", "features", R(r"\b(?:google maps?|location map|map)\b")),
    "reviews": ("Customer reviews", "feature", "features", R(r"\b(?:testimonials?|customer reviews?|reviews?)\b")),
    "newsletter": ("Newsletter", "feature", "features", R(r"\bnewsletter\b")),
    "chat": ("Chat button", "feature", "features", R(r"\b(?:whats ?app (?:button|chat|link)|live chat|chat ?bot)\b")),
    "notifications": ("Notifications", "feature", "features", R(r"\b(?:push )?notifications?\b")),
    "languages": ("More than one language", "feature", "features", R(r"\b(?:multi-?lingual|multi-?language|(?:two|three|\d) languages)\b")),
    "seo": ("Search engine setup (SEO)", "feature", "features", R(r"\bseo\b")),
    "mobile_friendly": ("Works on mobile", "constraint", "features", R(r"\b(?:mobile[- ]friendly|responsive|work(?:s)? on (?:mobile|phones?))\b")),
    "hosting": ("Domain and hosting", "constraint", "hosting", R(r"\b(?:domain(?: name)?|hosting|godaddy|hostinger)\b")),
    "revisions": ("Rounds of changes", "constraint", "done", R(r"\b(?:\d+|one|two|three) (?:rounds? of )?(?:revisions?|changes|corrections)\b")),
    "done": ("Definition of done", "constraint", "done", R(r"\b(?:done when|finished when|complete when|final approval|sign[- ]?off)\b")),
}

MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
WEEKDAY = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
LEAD = r"(?:(?:launch|live|ready|finish(?:ed)?|deliver(?:ed|y)?|complete[d]?|need(?:ed)? it|deadline(?: is)?|go live)\s+)?(?:(?:it|this)\s+)?(?:(?:by|before|on|until|till|latest by|no later than|is)\s+)?"
DATE = R(LEAD + r"\b(?:\d{1,2}(?:st|nd|rd|th)?(?: of)? " + MONTH + r"\b(?:,? \d{4})?|" + MONTH + r" \d{1,2}(?:st|nd|rd|th)?\b(?:,? \d{4})?|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b)")
DURATION = R(r"\b(?:with)?in (?:the next )?(?:\d+|one|two|three|four|five|six|a) (?:days?|weeks?|months?)\b")
LOOSE_DATE = R(r"\b(?:(?:by|before|on|in|until) )?(?:(?:this|next|coming) (?:week(?:end)?|month|" + WEEKDAY + r")|(?:the )?(?:end|start|middle) of (?:the |next |this )?(?:week|month|year|" + MONTH + r")|" + WEEKDAY + r"|tomorrow|(?:by|before|around|for) (?:diwali|holi|eid|christmas|new year|navratri|summer|winter)|" + r"(?:by|before|in) " + MONTH + r")\b(?! \d)")
PAGES = R(r"\b(?:\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|single)[- ]?(?:page|pager|pages)\b")
LOOSE_AMOUNT = R(r"\b(?:around|roughly|approx(?:imately)?|about|nearly|almost|\d+ ?(?:-|to|or)) ?$|\b(?:a few|few|some|several|many|couple of) $")
BUDGET = R(r"(?:budget(?: is| of|:)?\s*(?:around |about |roughly |approx(?:imately)? |max(?:imum)? |under |up ?to )?)?(?:(?:\u20b9|rs\.?|inr|\$|usd|\u20ac|\u00a3)\s?\d[\d,]*(?:\.\d+)?\s?(?:k|lakhs?|lacs?)?|\b\d[\d,]*(?:\.\d+)?\s?(?:k|lakhs?|lacs?|rupees|dollars)\b)")
COLOURS = R(r"\b(?:(?:light |dark |navy |pastel )?(?:red|blue|green|yellow|orange|purple|pink|black|white|gr[ae]y|brown|gold|silver|cream|beige|maroon|teal)(?:,? (?:and |& )?)?)+(?: (?:colou?rs?|theme|tones?))?\b")
STUFF = r"(?:content|text|copy|photos?|pictures?|images?|pics|logo|details|information|menu|descriptions?|write-?up)"
CLIENT_GIVES = R(r"\b(?:content|photos?|text|images?) (?:main|mai|mein|hum) (?:de|bhej)\w*(?: (?:dunga|dungi|denge|doonga))?\b|\b(?:i|we) (?:already )?have (?:the |all |some |raw )*(?:footage|content|photos?|pictures|images)\b|\b(?:i|we|(?:my|our) \w+)(?:'ll| will| can| am going to| are going to)? (?:send|provide|give|share|write|supply|email|upload)\b[^.!?\n]{0,40}?\b" + STUFF + r"\b(?:(?:,| and|,? and) (?:the )?" + STUFF + r"\b)*")
WRITING = r"(?:content|text|copy|photos?|pictures?|images?|descriptions?|write-?up)"
BUILDER_GIVES = R(r"\b(?:you (?:will |can |should |have to |need to |must )?(?:write|create|provide|arrange|handle) [^.!?\n]{0,20}?\b" + WRITING + r"|(?:need|want) you to (?:write|create|provide|arrange) [^.!?\n]{0,20}?\b" + WRITING + r")\b")

VAGUE = {
    "style": R(r"\b(?:modern|simple|clean|(?<!be )nice|good[- ]looking|beautiful|attractive|professional|premium|classy|elegant|minimal(?:ist)?|cool|stylish|unique|catchy|user[- ]friendly|high[- ]quality|best|decent|fancy|eye[- ]?catching|sleek|trendy|basic|normal|ach+[hi]+a?|ach+hi|badhiya|sundar|mast)\b"),
    "time": R(r"\b(?:asap|as soon as possible|quick(?:ly)?|soon|fast|urgent(?:ly)?|early|jaldi|immediately|at the earliest)\b"),
    "amount": R(r"\b(?:cheap|affordable|low[- ]budget|reasonable (?:price|budget|rate)|not too expensive|sasta|kam budget)\b"),
    "extent": R(r"\b(?:etc\.?|and so on|and stuff|things like that|basic features|all features|everything|usual pages|normal pages|necessary (?:pages|features))"),
}
VAGUE_WHY = {
    "style": "People picture different things when they read this word.",
    "time": "This does not give a date you can plan for.",
    "amount": "This does not give a number you can quote against.",
    "extent": "This does not say what is included and what is not.",
}

NEUTRAL = R(r"\bno later than\b|\bnot only\b|\bdon'?t forget\b|\bno problem\b|\bno issues?\b|\bcan'?t wait\b|\bwhy not\b|\bno more than\b|\bnot later than\b|\bno rush\b|\bnot just\b|\bno worries\b|\bdon'?t worry\b|\bno doubt\b")
LACKS = R(r"\b(?:don'?t|do not|doesn'?t|does not|didn'?t) (?:have|own)\b|\bhaven'?t (?:got|made|decided|chosen|finali[sz]ed)\b|\bwithout having\b|\bnahi(?:n)? hai\b|\byet to\b|\bnot (?:ready|decided|final(?:i[sz]ed)?)(?: yet)?\b")
NEG_BEFORE = R(r"\b(?:don'?t|do not|doesn'?t|does not|no need|not|no|never|without|skip|avoid|exclude|leave out|remove|drop|nor|neither|instead of|rather than)\b")
NEG_AFTER = R(r"\b(?:is |are |was )?(?:not|n't) (?:needed|required|necessary|important|wanted)\b|\b(?:isn'?t|aren'?t) (?:needed|required|necessary)\b|\bnot? need(?:ed)?\b|\bnahi(?:n)? (?:chahiye|chaiye|chahie)\b|\bmat (?:dal|rakh|kar)\w*\b")
DOUBT_BEFORE = R(r"\b(?:maybe|may be|perhaps|possibly|might|not sure|unsure|thinking (?:of|about)|considering|if possible|ideally|would be nice|nice to have|optional(?:ly)?|shayad|later|in (?:the )?future|eventually|if (?:the )?budget|if you can|if time|some ?day|do we need|should we|do you think|is it possible|wondering)\b")
DOUBT_AFTER = R(r"\b(?:maybe|perhaps|if possible|if (?:the )?budget|if time|later|in (?:the )?future|eventually|optional|would be (?:nice|good|great)|nice to have|not sure|let'?s see|we'?ll see|can wait|phase (?:2|two)|shayad|baad me(?:i)?n?|or something|or not|haven'?t decided|not decided|to be decided|tbd)\b")
RESET = R(r"\b(?:just|only|simply|need|want|should|must|add|include|have|has|is|are|please|will|i|we|you|it|chahiye)\b")
AGREE = R(r"^\W*(?:yes|yeah|yep|yup|ya|ok(?:ay)?|sure|sounds good|go ahead|great|perfect|done|agreed|please do|haa?n|theek hai|thik hai|sahi hai|good idea|love it|definitely|absolutely|of course|correct|right|\U0001F44D)(?![a-z])")
REFUSE = R(r"^\W*(?:no|nope|nah|nahi(?:n)?|not needed|not required|don'?t|leave it|skip)(?![a-z])")
MOTION = R(r"\b(?:animat\w*|motion|mov(?:e|es|ing)|transitions?|hover|scroll(?:ing)? effect|slid(?:e|es|ing)|fad(?:e|es|ing)|parallax|bounc\w*|spin\w*|gif)\b")

PROJECT_WORDS = {
    "app": R(r"\b(?:mobile|android|ios|iphone|phone) application\b|\bapp\b"),
    "design": R(r"\b(?:logo|branding|brand identity|poster|flyer|brochure|banner|business card|packaging)\b"),
    "video": R(r"\b(?:video|reel|animation|edit(?:ing)?)\b"),
    "event": R(r"\b(?:event|wedding|party|conference|workshop|fest|festival|seminar|exhibition|hackathon)\b"),
    "website": R(r"\b(?:web ?site|web ?page|site|landing page|online (?:shop|store)|web ?app|e-?commerce|domain|hosting|book\w* (?:\w+ )?online|online booking)\b"),
}
