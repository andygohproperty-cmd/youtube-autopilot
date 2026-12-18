"""McDonald's v4 (18 Dec 2026): the deep-round-2 script (research/deep-round-2/scripting/mcdonalds-script-v2.md)
with full-screen pictures (andy 18 Dec), a like/subscribe line ~35% in, and the new pipeline (split render,
whip entrances, thumbkit thumbnails, SFX kit, per-chapter music).

    python versions/build_mcd_v4.py   # writes versions/biz_explainers-20261102-v4.json
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
SRC = json.loads((HERE.parent / "queue" / "review" / "biz_explainers-20261102.json").read_text())


def photo(image, tag="", move=None, **kw):
    d = {"type": "photo", "image": image, **kw}
    if tag:
        d["tag"] = tag
    if move:
        d["move"] = move
    return d


def clip(broll, tag="", **kw):
    d = {"type": "clip", "broll": broll, **kw}
    if tag:
        d["tag"] = tag
    return d


def shots(*s):
    return {"shots": list(s)}


def cue(word, v):
    return {**v, "cue": word}


# (chapter, narration, visual, music mood or "")
B = [
    # ---- HOOK
    ("", "In May twenty twenty-four, McDonald's did something big companies almost never do: it published its own prices, just to win an argument with the internet.",
     shots(clip("smartphone scrolling news at night", "MAY 2024"), cue("published", photo("McDonald's restaurant sign night", "AN OPEN LETTER"))), "hook"),
    ("", "An eighteen-dollar Big Mac meal had gone viral, and the company's answer was a letter that said, in effect, that's one restaurant out of thirteen thousand seven hundred, and anyway, we don't set the prices. Our owners do.",
     shots({"type": "stat", "value": "$18", "label": "One Big Mac meal that went viral", "bgBroll": "fast food receipt printing"},
           cue("thirteen", {"type": "stat", "value": "1 OF 13,700", "label": "US McDonald's restaurants", "bgBroll": "highway restaurants aerial"}),
           cue("we don't", {"type": "quote", "text": "We don't set the prices. *Our owners do.*", "who": "McDonald's USA open letter, May 2024", "bgBroll": "fast food counter"})), ""),
    ("", "But you weren't imagining it. A Big Mac went from four thirty-nine to five twenty-nine in five years, and that's McDonald's own number.",
     {"type": "bars", "title": "Average US Big Mac price", "items": [{"label": "2019", "value": 4.39, "prefix": "$", "at": "four"}, {"label": "2024", "value": 5.29, "prefix": "$", "color": "red", "at": "five twenty"}], "bgBroll": "burger close up"}, ""),
    ("", "But here's what the letter didn't mention: every time that price goes up, someone takes a cut of the extra money you pay, and it isn't the cook, and it's usually not the owner either.",
     shots(clip("cashier taking payment fast food", "THE EXTRA MONEY"), cue("cook", clip("fast food kitchen cook grill")), cue("owner", clip("restaurant manager counting cash"))), ""),
    ("", "Ninety-five percent of owners say their profits fell, and customers walked away. And the company? Its operating margin was forty-six percent, the kind of number you'd expect from a software firm, not a burger chain.",
     shots({"type": "stat", "value": "95%", "label": "of owners say their profits fell", "sub": "independent owners' survey, 2026", "color": "red", "bgBroll": "empty restaurant interior"},
           cue("operating", {"type": "stat", "value": "46%", "label": "McDonald's operating margin, 2025", "sub": "company 10-K", "bgBroll": "stock market screen"})), ""),
    ("", "The reason goes back to a deal from nineteen fifty-seven, dreamed up by a man most people have never heard of. And it explains something even stranger: why the people who are supposed to set McDonald's prices say they no longer really do.",
     shots(photo("1950s contract document signing", "A DEAL FROM 1957", "in"), cue("stranger", clip("menu board fast food prices"))), ""),
    ("", "So let's follow one dollar from your tray, and find out who actually made McDonald's so expensive.",
     clip("dollar bill on table close up", "FOLLOW ONE DOLLAR"), ""),
    # ---- CH 1
    ("The bill everyone agrees on", "First, the honest part. A lot of this really is costs.",
     clip("restaurant kitchen busy", "THE HONEST PART"), "tension"),
    ("", "Wages went up, and in California the fast-food minimum jumped to twenty dollars an hour in twenty twenty-four. Beef, paper, packaging and energy all went up too, and ninety-nine percent of owners say they felt it.",
     shots({"type": "stat", "value": "$20/HR", "label": "California fast-food minimum wage, April 2024", "bgBroll": "fast food worker"},
           cue("Beef", clip("beef patties grill")), cue("ninety-nine", {"type": "waffle", "from": 0, "to": 99, "label": "of owners say costs rose", "bgBroll": "warehouse food boxes"})), ""),
    ("", "If that were the whole story, this video would be two minutes long. Everything costs more, so burgers do too. The end.",
     photo("hamburger close up", "THE END?", "out"), ""),
    ("", "But it isn't the whole story, because those costs land on one person, and the extra money you pay lands on someone else.",
     {"type": "versus", "left": {"name": "COSTS", "sub": "land on the owner", "at": "costs"}, "right": {"name": "YOUR EXTRA $", "sub": "lands on someone else", "color": "red", "at": "extra"}, "bgBroll": "fast food counter customers"}, ""),
    ("", "To see who, meet the person in the middle. Call her the owner of a typical American McDonald's, an example we've built from McDonald's own disclosures.",
     clip("restaurant owner behind counter", "A TYPICAL OWNER (EXAMPLE)"), ""),
    ("", "Her restaurant sells about four million dollars a year, which sounds like a fortune. Hold onto that number, because later we're going to find out how much of it she actually keeps.",
     {"type": "stat", "value": "$4,060,000", "label": "average US franchised restaurant sales a year", "sub": "McDonald's FDD 2025", "bgBroll": "drive thru cars night"}, ""),
    ("", "But first, we need to know who she pays. And that story starts with a milkshake salesman who had the opposite problem: everyone was getting rich except him.",
     shots(clip("milkshake being made"), cue("salesman", photo("vintage milkshake mixer", "1954", "in"))), ""),
    # ---- CH 2
    ("The salesman who wasn't getting paid", "In nineteen fifty-four, Ray Kroc was fifty-two and selling milkshake mixers, when one tiny restaurant in San Bernardino, California, ordered eight of them. Nobody needed eight.",
     shots(photo("Ray Kroc", "RAY KROC, 52", "in"), cue("San Bernardino", {"type": "map", "view": "usa", "points": [{"name": "San Bernardino", "sub": "1954", "lon": -117.29, "lat": 34.11, "at": "San"}], "tag": "8 MIXERS"})), "story"),
    ("", "So he drove out to see why. He found the McDonald brothers selling fifteen-cent hamburgers so fast that the line never stopped.",
     shots(clip("vintage car driving desert road"), cue("brothers", photo("McDonald's San Bernardino 1950s", "15¢ HAMBURGERS", "left"))), ""),
    ("", "Kroc talked his way into becoming their franchise agent. He'd sell the McDonald's system to owners across the country and take a small cut of their sales.",
     shots(photo("oldest McDonald's Downey California", "THE FRANCHISE AGENT", "right"), cue("across", clip("american highway road trip"))), ""),
    ("", "How small? Kroc's company kept just one point four percent of each restaurant's sales. A busy McDonald's might take in two hundred and fifty thousand dollars a year. Kroc's share of that was about three thousand five hundred, before his own costs.",
     shots({"type": "donut", "value": 1.4, "title": "Kroc's cut of sales", "bgBroll": "cash register vintage"},
           cue("Kroc's share", {"type": "stat", "value": "~$3,500", "label": "Kroc's share of a $250,000 year", "bgBroll": "counting coins"})), ""),
    ("", "And the contract with the brothers was strict. Kroc couldn't change it without them, and they weren't keen to change anything.",
     clip("signing contract pen close up", "A STRICT CONTRACT"), ""),
    ("", "So the owners he signed up were doing well, and the brothers were doing well. But Ray Kroc's company, the one selling the whole idea, was struggling to pay its bills.",
     {"type": "bars", "title": "Who was doing well", "items": [{"label": "Owners", "value": 8, "at": "owners"}, {"label": "Brothers", "value": 7, "at": "brothers"}, {"label": "Kroc", "value": 1, "color": "red", "at": "Kroc's"}], "bgBroll": "unpaid bills desk"}, ""),
    ("", "That's when a man called Harry Sonneborn walked in. He'd been a finance executive at Tastee-Freez, and he took a big pay cut to join a company that wasn't making money.",
     shots(clip("1950s office businessman", "HARRY SONNEBORN"), cue("Tastee", photo("Tastee-Freez sign", "EX-TASTEE-FREEZ FINANCE", "in"))), ""),
    ("", "Why would he do that? Because he'd spotted something everyone else had missed. The money in McDonald's wasn't in the burgers. It was under them.",
     shots(clip("burger on tray"), cue("under", clip("aerial view land plot construction", "UNDER THEM"))), ""),
    # ---- CH 3
    ("Own the ground", "In nineteen fifty-seven, Sonneborn set up a company called Franchise Realty. Here's how it worked, in three steps.",
     photo("McDonald's restaurant 1960s", "FRANCHISE REALTY, 1957", "in"), "reveal"),
    ("", "One: find a good corner and buy the land on a long payment plan. Two: get a bank loan to put up the building. Three: lease the whole thing to the owner, with a markup on top. That markup started at twenty percent and later rose to forty.",
     shots(clip("empty street corner lot", "1. BUY THE LAND"), cue("Two", clip("building construction timelapse", "2. BORROW TO BUILD")),
           cue("Three", clip("handing over keys", "3. LEASE IT TO THE OWNER")),
           cue("markup started", {"type": "bars", "title": "Markup on the lease", "items": [{"label": "Start", "value": 20, "prefix": "+", "at": "twenty"}, {"label": "Later", "value": 40, "prefix": "+", "color": "red", "at": "forty"}], "unit": "%", "bgBroll": "real estate documents"})), ""),
    ("", "And once a restaurant's sales passed a set level, the rent rose with them. Five percent of everything above the line.",
     {"type": "line", "direction": "up", "label": "Rent: 5% of sales above the line", "tag": "RENT RISES WITH SALES", "bgBroll": "stock chart rising"}, ""),
    ("", "Now think about what that does. McDonald's gets paid twice, once for the brand and once for the building, and if an owner fails, the land still belongs to McDonald's.",
     shots({"type": "versus", "left": {"name": "BRAND", "sub": "royalty", "at": "brand"}, "right": {"name": "BUILDING", "sub": "rent", "color": "red", "at": "building"}, "vs": "+", "bgBroll": "money counting machine"},
           cue("fails", clip("for lease sign empty restaurant", "THE LAND STAYS"))), ""),
    ("", "If this is useful so far, a like and a subscribe really help the channel. Because the next part is where it gets strange.",
     clip("aerial suburb restaurants night"), ""),
    ("", "Kroc later wrote that this was the beginning of real income for McDonald's.",
     {"type": "quote", "text": "the beginning of *real income*", "who": "Ray Kroc, on Franchise Realty", "bgBroll": "old book pages turning"}, ""),
    ("", "You might have heard the famous line, you're not in the burger business, you're in the real estate business. To be accurate, that exact sentence comes from the twenty sixteen film The Founder. But the idea was real. Sonneborn sold bankers on McDonald's as a property business.",
     shots(clip("old film projector", "A MOVIE LINE (2016)"), cue("But the idea", clip("bank vault door", "BUT THE IDEA WAS REAL"))), ""),
    ("", "And bankers bought it. By nineteen fifty-nine, the hundredth McDonald's had opened. In nineteen sixty-one, three insurance companies lent one and a half million dollars, and Kroc used the money machine to buy out the brothers for two point seven million.",
     shots({"type": "stat", "value": "100", "label": "McDonald's restaurants by 1959", "bgBroll": "vintage american diner"},
           cue("buy out", {"type": "stat", "value": "$2.7M", "label": "Buyout of the McDonald brothers, 1961", "color": "red", "bgBroll": "signing cheque"})), ""),
    ("", "But the man who built the machine didn't stay to run it. In nineteen sixty-seven Sonneborn thought a recession was coming and wanted to stop building. Kroc wanted to keep going. Sonneborn resigned.",
     shots({"type": "versus", "left": {"name": "SONNEBORN", "sub": "stop building", "at": "Sonneborn thought"}, "right": {"name": "KROC", "sub": "keep going", "color": "red", "at": "Kroc wanted"}, "bgBroll": "storm clouds city"},
           cue("resigned", clip("empty office chair", "1967: HE RESIGNED"))), ""),
    ("", "His machine stayed. And today it's paying out on a scale he never saw.",
     clip("city lights aerial night", "THE MACHINE STAYED"), ""),
    # ---- CH 4
    ("The machine today", "By the end of last year there were forty-five thousand McDonald's restaurants, and about ninety-five out of every hundred are run by owners like ours, not by the company.",
     shots({"type": "stat", "value": "45,356", "label": "McDonald's restaurants, end of 2025", "bgBroll": "McDonalds restaurant exterior"},
           cue("ninety-five", {"type": "waffle", "from": 0, "to": 95, "label": "run by franchise owners", "bgBroll": "fast food workers"})), "tension"),
    ("", "And here's the number that tells you what McDonald's really is. From those owners, it collected about six billion dollars in royalties for using the brand, and ten point four billion in rent.",
     {"type": "bars", "title": "Paid by owners to McDonald's, 2025", "items": [{"label": "Royalties", "value": 6.0, "prefix": "$", "at": "six"}, {"label": "Rent", "value": 10.4, "prefix": "$", "color": "red", "at": "ten point"}], "unit": "B", "bgBroll": "money counting machine"}, ""),
    ("", "It makes more as a landlord than as McDonald's.",
     photo("McDonald's golden arches sign", "LANDLORD", "in"), ""),
    ("", "And it barely has to cook. The restaurants McDonald's runs itself made it one point four billion in profit, but the owners' restaurants made it thirteen point nine billion. That's ten times as much, for a fraction of the work.",
     {"type": "bars", "title": "Restaurant margins, 2025", "items": [{"label": "Runs it", "value": 1.4, "prefix": "$", "at": "one point"}, {"label": "Rents it", "value": 13.9, "prefix": "$", "color": "red", "at": "thirteen"}], "unit": "B", "bgBroll": "fast food kitchen cook grill"}, ""),
    ("", "But the real trick isn't how big the rent is. It's how it's calculated. Rent and royalties are both set as a percentage of the restaurant's sales, with a minimum floor.",
     clip("receipt printing close up", "HOW IT'S CALCULATED"), ""),
    ("", "Not a percentage of profit. A percentage of sales.",
     {"type": "text", "lines": [{"text": "NOT % OF PROFIT", "at": "Not"}, {"text": "% OF SALES", "at": "A percentage", "color": "red"}], "bgBroll": "cash register sales"}, ""),
    ("", "So when the price of your Big Mac goes up, sales go up, and McDonald's cut goes up automatically. The higher wages, the dearer beef, the paper cups? Those are the owner's problem.",
     shots({"type": "chain", "steps": [{"label": "Price up"}, {"label": "Sales up"}, {"label": "McDonald's cut up", "owned": True}], "tag": "AUTOMATIC", "bgBroll": "burger on tray"},
           cue("higher wages", clip("tired restaurant worker", "THE OWNER'S PROBLEM"))), ""),
    ("", "You'd think every franchise works this way. It doesn't. Chick-fil-A actually takes a bigger bite: fifteen percent of sales, plus half of whatever profit is left.",
     shots(clip("chicken sandwich restaurant", "CHICK-FIL-A"), cue("fifteen", {"type": "stat", "value": "15% + 50%", "label": "of sales, plus half the profit", "sub": "Chick-fil-A operator terms", "bgBroll": "fried chicken sandwich"})), ""),
    ("", "That sounds worse. But look at what happens when costs rise. The owner's profit shrinks, and half of a smaller profit is smaller. Chick-fil-A feels the squeeze with its operators. McDonald's mostly doesn't.",
     {"type": "versus", "left": {"name": "CHICK-FIL-A", "sub": "shares the squeeze", "at": "Chick"}, "right": {"name": "McDONALD'S", "sub": "paid off the top", "color": "red", "at": "McDonald's mostly"}, "bgBroll": "drive thru line cars"}, ""),
    ("", "One company shares the pain. The other is paid before the pain starts. And that brings us back to our owner.",
     clip("restaurant owner behind counter", "BACK TO OUR OWNER"), ""),
    # ---- CH 5
    ("Follow one dollar", "Remember her four million dollars? Let's see where it goes. Take ten dollars off her counter.",
     clip("ten dollar bill close up", "TAKE $10"), "story"),
    ("", "Food, paper, crew, utilities and advertising eat most of it, and in McDonald's own example restaurant, about two dollars and fifty cents is left before occupancy costs.",
     {"type": "bars", "title": "Of $10 in sales (McDonald's example)", "items": [{"label": "Sales", "value": 10, "prefix": "$", "at": "Food"}, {"label": "Left", "value": 2.54, "prefix": "$", "color": "red", "at": "two dollars"}], "bgBroll": "fast food kitchen busy"}, ""),
    ("", "Out of that two fifty comes her rent. McDonald's says effective rent across its owners runs from nothing up to a third of sales, so let's say hers is ten percent. That's a dollar, gone.",
     shots(clip("paying rent cash hands"), cue("ten percent", {"type": "stat", "value": "-$1", "label": "her rent at 10% of sales (example)", "color": "red", "bgBroll": "dollar bills falling"})), ""),
    ("", "And out of what's left, she pays back the loan for a restaurant that cost somewhere between one and a half and two point eight million dollars to open.",
     {"type": "stat", "value": "$1.5M - $2.8M", "label": "to open a US McDonald's", "sub": "McDonald's FDD 2025", "bgBroll": "bank loan documents"}, ""),
    ("", "Then, in twenty twenty-four, McDonald's raised the royalty on new US restaurants from four percent to five, which on a typical store is about thirty-six thousand dollars a year.",
     shots(photo("McDonald's restaurant drive-thru", "ROYALTY 4% → 5%", "right"), cue("thirty-six", {"type": "stat", "value": "+$36,000", "label": "a year, on a typical store", "color": "red", "bgBroll": "calculator bills"})), ""),
    ("", "And the next bill is already on its way. Owners expect a remodel cycle from around twenty twenty-seven, at four hundred to seven hundred thousand dollars per restaurant. Paid by them, on buildings McDonald's often owns.",
     shots(clip("restaurant renovation construction", "THE 2027 REMODEL"), cue("four hundred", {"type": "stat", "value": "$400K - $700K", "label": "per restaurant, paid by owners", "bgBroll": "construction scaffolding"})), ""),
    ("", "Asked about the pressure, chief executive Chris Kempczinski said owners still have a lot of borrowing capacity.",
     {"type": "quote", "text": "a lot of *borrowing capacity*", "who": "Chris Kempczinski, McDonald's CEO", "bgBroll": "corporate office building"}, ""),
    ("", "To be fair, plenty of owners do well. McDonald's says about two thirds beat the benchmark in that example, and for a lot of people this is still a very good business.",
     {"type": "waffle", "from": 0, "to": 66, "label": "beat McDonald's benchmark", "bgBroll": "happy restaurant staff"}, ""),
    ("", "But in a twenty twenty-six survey by an independent owners' group, nearly eight in ten said their cash flow can't cover the reinvestment McDonald's requires.",
     {"type": "waffle", "from": 0, "to": 79, "label": "say cash flow can't cover reinvestment", "color": "red", "bgBroll": "worried man paperwork"}, ""),
    ("", "And one answer stood out more than the rest. Remember that letter saying the owners set the prices?",
     clip("smartphone scrolling news at night", "REMEMBER THE LETTER?"), ""),
    # ---- CH 6
    ("Who really sets the price?", "In that same survey, ninety-seven percent of owners said their control over pricing had been weakened, or taken away.",
     {"type": "stat", "value": "97%", "label": "of owners: pricing control weakened or removed", "sub": "independent owners' survey, 2026", "color": "red", "bgBroll": "menu board fast food prices"}, "reveal"),
    ("", "McDonald's runs national deals, value menus and app offers that owners are pushed to join. So the letter said owners set the prices, but almost all of them say they don't, not really.",
     shots(clip("fast food app phone order", "NATIONAL DEALS"), cue("So the letter", {"type": "quote", "text": "Our owners *set the prices*.", "who": "the letter, May 2024. 97% of owners disagree.", "bgBroll": "fast food counter"})), ""),
    ("", "And that works out neatly for the company. Raise prices, and its cut rises with sales. Cut prices with a value deal, and the owner's margin takes the hit first. Either way, you blame the person behind the counter.",
     shots({"type": "versus", "left": {"name": "PRICES UP", "sub": "McDonald's cut rises", "at": "Raise"}, "right": {"name": "PRICES DOWN", "sub": "owner takes the hit", "color": "red", "at": "Cut prices"}, "bgBroll": "fast food counter customers"},
           cue("Either way", clip("cashier fast food counter", "YOU BLAME THE COUNTER"))), ""),
    ("", "But customers noticed anyway. In mid twenty twenty-four, McDonald's global sales at existing restaurants fell for the first time since the pandemic, and Kempczinski admitted that price increases had made people rethink their habits.",
     shots({"type": "line", "direction": "down", "label": "Global same-store sales, mid-2024", "tag": "FIRST DROP SINCE COVID", "bgBroll": "empty drive thru"},
           cue("Kempczinski", clip("people walking past restaurant"))), ""),
    ("", "So the five-dollar meal deals arrived, then Extra Value Meals, about fifteen percent cheaper. And they did bring people back.",
     shots({"type": "stat", "value": "$5", "label": "meal deal, summer 2024", "bgBroll": "burger fries meal"}, cue("did bring", clip("busy drive thru cars", "THEY CAME BACK"))), ""),
    ("", "Which leaves one last question. If customers pay more, and owners keep less, where did the money go?",
     clip("dollar bill on table close up", "WHERE DID THE MONEY GO?"), ""),
    # ---- CH 7
    ("The verdict", "Some of it went exactly where McDonald's says. Wages, food and paper really do cost more, and nobody in this story is making that up.",
     clip("restaurant kitchen busy", "COSTS ARE REAL"), "resolve"),
    ("", "But look at the design. The owner carries the costs and the blame, you carry the price, and McDonald's takes its slice off the top of every sale before anyone knows if there's a profit.",
     {"type": "chain", "steps": [{"label": "You: the price"}, {"label": "Owner: costs + blame"}, {"label": "McDonald's: off the top", "owned": True}], "tag": "THE DESIGN", "bgBroll": "fast food counter customers"}, ""),
    ("", "So who made McDonald's so expensive? Not one greedy decision last year. A very clever one, in nineteen fifty-seven.",
     photo("1950s contract document signing", "1957", "in"), ""),
    ("", "Harry Sonneborn left the company because he thought it was building too much. It kept building anyway, and today his idea brings in ten billion dollars a year in rent.",
     shots(clip("city lights aerial night"), cue("ten billion", {"type": "stat", "value": "$10.4B", "label": "rent a year, from his idea", "color": "red", "bgBroll": "highway restaurants aerial"})), ""),
    ("", "Back when a hamburger cost fifteen cents, the burger was the business. Now the burger pays the rent.",
     shots(photo("McDonald's San Bernardino 1950s", "15¢", "out"), cue("Now", photo("McDonald's golden arches sign", "THE BURGER PAYS THE RENT", "in"))), ""),
    ("", "And the next test is already scheduled. When that remodel bill lands from twenty twenty-seven, someone will have to pay for it, so next time you order, watch the menu board.",
     shots(clip("restaurant renovation construction"), cue("watch", clip("menu board fast food prices", "WATCH THE MENU BOARD"))), ""),
    ("", "Because once you start following the percentage instead of the price, you'll see the same design in a lot of the businesses you use every day.",
     clip("city street shops night", ""), ""),
]

segments = []
for ch, text, vis, mood in B:
    seg = {"narration": text, "broll_query": "fast food restaurant", "on_screen": "", "chapter": ch, "visual": vis}
    # music: musicplan's chapter arc picks the moods (a new track per chapter, never reused)
    segments.append(seg)

plan = dict(SRC["plan"])
plan.update({
    "title": "Why McDonald's Wins Every Time Your Burger Gets Pricier",
    "alt_titles": ["Why McDonald's Got So Expensive (Follow the Rent)", "McDonald's Doesn't Set Its Prices. So Who Does?"],
    "segments": segments,
    "thumbnail_text": "WHO GETS YOUR *$18*",
    "thumbnail_segment": 33,
    "alt_thumbnail_text": "IT'S *NOT* THE BURGERS",
    "alt_thumbnail_segment": 21,
})
plan["sources"] = plan["sources"] + [
    "https://www.dir.ca.gov/dlse/Fast-Food-Minimum-Wage-FAQ.htm",
    "https://thehustle.co/why-it-only-costs-10k-to-own-a-chick-fil-a-franchise",
]
plan["description"] = (
    "When a Big Mac gets pricier, who gets the extra money? Not the cook, and usually not the owner. "
    "This is the 1957 deal by Harry Sonneborn that turned McDonald's into a landlord paid off the top of every sale, "
    "why owners say they've lost control of prices, and what that means for your next order.\n\n"
    "Chapters:\n0:00 Intro\n1:00 The bill everyone agrees on\n2:15 The salesman who wasn't getting paid\n"
    "4:10 Own the ground\n6:05 The machine today\n8:00 Follow one dollar\n10:05 Who really sets the price?\n11:35 The verdict\n\n"
    "The typical owner in this video is an example built from McDonald's own disclosures (FDD 2025), not a real person.\n\n"
    "Sources:\n" + "\n".join(plan["sources"]))
plan["originality_note"] = ("Original script and analysis (deep-round-2 rewrite): own structure, worked $10 example, Chick-fil-A "
                            "foil, labelled example owner; narration by TTS; visuals from licensed stock and Wikimedia Commons with credits.")
out = {"channel": SRC["channel"], "channel_overrides": SRC.get("channel_overrides", {}),
       "research_notes": SRC["research_notes"], "plan": plan}
(HERE / "biz_explainers-20261102-v4.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(len(segments), "segments,", sum(len(s["narration"].split()) for s in segments), "words")
