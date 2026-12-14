# Orbital Curbside: hook, timing plan and Q&A prep

DECA Innovation Plan (EIP), 2026–27. The presentation is 15 minutes, **including** judge questions. The judge plays a venture capitalist deciding whether the concept is viable and worth exploring further. No power or internet is supplied, so charge the laptop and use the offline demo.

Every number below comes from our model files (`results/*.json`, `paper/paper_numbers.json`) or a cited source in the paper. Items marked **[__]** are placeholders you must fill in.

---

## 1. The 40-second hook (cover slide)

Written for a judge who has never heard of space junk.

> "Look up tonight and you won't see it. But right now, about forty-seven thousand objects that we can track are racing around Earth at about twenty-seven thousand kilometres an hour. Two out of every three are junk: dead satellites, old rocket parts and broken pieces.
>
> When two of them crash, they shatter into thousands more. And the satellites we use every day, for maps, weather and the internet, have to fly through it.
>
> Today, cleaning up just one piece of junk costs forty to ninety million dollars. We're building a cheaper way: a garbage truck for space. That's Orbital Curbside."

Delivery:
- Say it slowly; it's about 110 words, so 40–45 seconds.
- Pause after "thousands more". Look at the judge on "a garbage truck for space".
- Don't read the slide.

Where the hook's facts come from: 47,000 tracked / 16,000 working (ESA DISCOSweb, Oct 2026, so about two in three are not working); 27,000 km/h is orbital speed at 400–1,000 km (basic physics, 7.4–7.7 km/s); the 2009 Iridium–Cosmos crash made about 2,200 tracked pieces (CelesTrak).

**10-second version** (for hallway or elevator use):
> "Orbital Curbside is a space garbage truck. One electric spacecraft removes ten dead satellites per trip by letting Earth's bulge line their orbits up, at about an eighth of today's price per object."

---

## 2. Timing plan (target about 11 minutes, leaving about 3–4 for questions)

The deck tells one simple story: what's up there → why it matters → why it isn't fixed → who pays → our idea → how it works → proof → money → ask.

| Slides | Section | Target time |
|---|---|---|
| 1–3 | Hook, title, contents | 1:00 |
| 4 | I. Overview: the idea on one page | 0:35 |
| 5–7 | II. Business Opportunity: the junk, why it matters, why it isn't fixed | 2:10 |
| 8–9 | III. Customer Segments: who pays, our first route | 1:30 |
| 10–11 | IV. Unique Value Proposition: one trip, ten pickups; Earth does the steering | 1:15 |
| 12–14 | V. Solution: four steps, the truck, proof | 1:50 |
| 15 | Live demo (offline) | 0:45–1:00 |
| 16–17 | V. Solution: the money, risks and roadmap | 1:30 |
| 18 | VI. Conclusion and ask | 0:40 |
| 19–20 | Bibliography and appendix (not presented; for questions) | – |

The spoken script is about 1,520 words, which is about 10½ minutes at a calm pace, plus about 1 minute of demo. That leaves only about 3½ minutes for questions, so if your practice runs long, cut the "Q&A backup" material you're tempted to add aloud, and shorten slide 7 (skip the market number) and slide 17 (read only the risk titles).

**Practise with a timer.** If you're past 6:00 when you reach slide 10, shorten the demo to 30 seconds.

**Demo fallback:** if the laptop or demo fails, stay on slide 15. The screenshot is the same scene; say "this is the route from our simulation" and continue.

---

## 3. Likely judge questions and answers

Keep each answer to 20–30 seconds: answer, one piece of evidence, then stop.

### Is it new? Is it real?

**Q1. Hasn't someone already done this?**
> "The physics, yes. Using Earth's bulge to plan multi-target routes was studied for ESA's 2017 GTOC9 competition and by researchers like Di Carlo and Vasile, and again in a 2026 IAC paper. What's new is turning it into a priced service: two products, on today's real catalogue, with a cost model and a reusable truck. Nobody we found is selling that."

**Q2. Who are your competitors?**
> "Astroscale and ClearSpace are building capture missions, mostly one or two objects per contract. Starfish Space has a US disposal contract. We see them as potential partners, because they're solving capture. Our edge is the route planning and the per-object price."

**Q3. Why should we believe a high-school student's math?**
> "I checked it against NASA JPL's winning GTOC9 solution: across their 113 legs I'm within 2.2 percent, with a correlation of 0.99. I also checked my orbit predictions against SGP4, the model used for real satellite tracking, and they match within 0.06 degrees. The code and data are public in my repository."

**Q2b. There are 47,000 pieces up there. How can 10 at a time ever matter? Who could afford to remove them all?**
> "Nobody has to remove them all. More than half are small fragments that can't be grabbed. The danger sits in about five hundred big dead rocket stages and satellites, because they're what shatter into thousands of new pieces. Experts ranked the fifty worst: removing just those would cut the risk of junk-making crashes about in half. NASA's models say removing about five big objects a year could keep low orbit from getting worse, and one of our reusable trucks does about eight a year."

Sources: ESA Space Environment Report (more than half of tracked objects are fragments from 500+ breakups); McKnight, IAA memo (about 480 massive derelicts in LEO, about 810 tonnes); McKnight, Top 50 update presented at IAC 2025 (about half; top 10 about 30%), reported by [Ars Technica via Slashdot](https://science.slashdot.org/story/25/10/06/0148246/removing-50-objects-from-orbit-would-cut-danger-from-space-junk-in-half) and [heise](https://heise.de/-10728122); Liou & Johnson (2009) and Liou (2011), NASA ([NTRS](https://ntrs.nasa.gov/citations/20120013266)), where NASA itself calls "about 5 a year" a notional planning benchmark.

**Q2c. Are your first-route stages on that most-dangerous list?**
> "No, and I want to be upfront about it. The worst-fifty list is mostly Russian and Soviet stages (34 of 50) and Chinese ones (10). My first route uses US, Indian and French stages because their owners can say yes today and cheap rideshares already go there. That route proves the truck. The 1.4-tonne Soviet SL-8 stages, which are on the list, fit our truck and are the next route, once Russia agrees. The 9-tonne SL-16 stages at the top of the list are too heavy for a ten-stop truck; they'd need a bigger tug or a partner."

### Customers and market

**Q4. Has anyone said they'd pay?**
> Answer honestly from your interview log.
> - If you have no interviews yet: "Not yet. Customer validation is the first thing this funding pays for. I've drafted the interview guide and contacted [__number__] people."
> - If you have interviews: give **real** counts and quotes only, for example "[__N__] interviews; [__finding__]."
>
> **Never invent a result.**

**Q5. Iridium's CEO said $10,000 per satellite. You're at $12 million. Isn't that a fail?**
> "It's a real gap and I show it on purpose. We're about eight times cheaper than one mission per object, and reuse takes us to about $5.2 million. Operators may never pay the full cost. That's why agencies, who already pay $40 to $90 million per object, are our first customer, and why pricing is my first interview question."

**Q6. How big is the market?**
> "Analysts put debris monitoring and removal at about $1.1 to $1.6 billion in 2025, with removal alone around $150 million and growing fast. These reports disagree, so I don't build on them. I build bottom-up: public removal contracts already total hundreds of millions of dollars, at $40 to $93 million per object."

**Q7. Why agencies first and not operators?**
> "Agencies have budgets now: ESA, JAXA, the UK and the US Space Development Agency have all signed contracts. Operators own their objects, which makes them legally simpler, but they're price-sensitive. So operators are early design partners, and agencies are first revenue."

**Q8. Why would insurers care?**
> "Insurers carry the cost of collisions and failed satellites. A proven removal service lets them offer removal-backed policies. They won't commit before a demo, so they're third."

**Q8b. Isn't Iridium being bought by Rocket Lab?**
> "Yes. Rocket Lab agreed in June 2026 to buy Iridium for about $8 billion, with closing expected in mid-2027. That could help us: Rocket Lab builds and launches spacecraft and would own the dead first-generation Iridium satellites, so it's both a possible customer and a possible launch or bus partner."

### Technology and feasibility

**Q9. How do you actually grab the object?**
> "That's the hardest, least-proven part, and I say so. Nobody has captured a tumbling rocket stage yet. Japan's ADRAS-J2 plans to try around 2027–28. Our plan is to partner with whoever proves capture, not invent our own arm."

**Q10. What's in the deorbit kit?**
> "A small solid rocket motor plus an attachment and avionics. It lowers the object's lowest point to 250 km, so it re-enters within months. For the stages on our first route it's about 85 kg; for a 1.4-tonne SL-8 stage, about 130 kg. The price is my biggest unknown: I assume $1.5 million each, and I'm testing that with experts."

**Q11. Why electric propulsion?**
> "Electric engines are about five times more fuel-efficient. Our first route takes about 200 kg of xenon from launch to the last stop. Once on the route, it only changes cost per object by a few percent versus chemical, because fuel is cheap. It matters a lot when the truck must change its tilt after launch: to reach the SL-8 stages, a chemical truck would launch at about 4 tonnes. And an electric truck can run about five routes without refuelling."

**Q12. Why does waiting help?**
> "Earth's equatorial bulge makes every orbit plane slowly rotate, faster at lower heights. If I park slightly above or below a target, the planes drift into line for free. Closing a 19-degree gap by brute force costs about 1,094 kg of propellant; drifting for a year costs about 19 kg."

**Q13. Isn't 16 months slow?**
> "Time costs money, about $5 million a year in operations, so my planner prices time explicitly. For the electric truck one day is worth about 11 m/s of Δv. The route is the cost-optimal trade, not just the fuel-optimal one."

**Q13b. How does it get to space?**
> "On a SpaceX rideshare, the cheapest ride, at about $7,500 per kilogram. It only goes to one kind of orbit, sun-synchronous. That's why our first route targets stages already in that band: the truck reaches its first one 80 days after launch. For the Soviet SL-8 stages, which are tilted differently, it would spend about a year changing its tilt, which raises the cost to about $13 million each. A dedicated rocket like Rocket Lab's Neutron costs $4 to $7 million more per removal."

**Q14. What about falling debris hurting someone?**
> "Small objects burn up completely. Heavy ones get a controlled re-entry over the open ocean. That's also why we don't target the 9-tonne SL-16 stages: their kits would weigh about 870 kg."

**Q15. Can you legally touch those Soviet rocket stages?**
> "Not without Russia's consent. Article VIII of the Outer Space Treaty keeps objects under their owner's control. So our first route uses stages owned by the US, India and France, and the SL-8 cluster comes later, with consent."

### Money

**Q16. Where do your cost numbers come from?**
> "Launch from SpaceX's published rideshare price, truck hardware from NASA's 2023 cost study ($50 to $115 million), and xenon from market data. Kit cost, operations and insurance are my own assumptions, and they're marked as such in the appendix."

**Q17. What's your biggest risk to the price?**
> "Truck hardware. Across NASA's range it swings cost per removal from $9.0 million to $16.0 million. Fuel barely matters."

**Q18. How confident is the $12.2 million?**
> "I ran 20,000 Monte Carlo cases on the uncertain inputs. Eighty percent land between $11.2 million and $15.4 million. That's model uncertainty, not flight data."

**Q19. What would you charge, and how do you make money?**
> "A fixed fee per object, paid on confirmed deorbit. At a 20 percent margin that's about $15.3 million per object on a single route, falling with reuse. The final price depends on what interviews show customers will pay."

**Q20. What exactly is the ask for?**
> "Seven hundred fifty thousand dollars for twelve months: four hundred thousand to design and test the rocket kit, two hundred thousand to plan a small test trip with a spacecraft partner, and one hundred fifty thousand to sign our first customers and get permissions."
>
> (The amount and the split are a draft: confirm them with your advisor.)
>
> Fill in the amount with your advisor; don't invent one in the room.

**Q21. What happens next if we fund you?**
> "First, validate pricing with operators and agencies. Then sign a capture partner. Then a pathfinder with two or three stops for one paying customer, around 2028–29. The first ten-stop truck follows from 2029."

### If you don't know

> "That's a great question, and I don't know yet. Here's how I'd find out: [who you'd ask or what you'd test]."

Judges reward honesty over bluffing.

---

## 4. Numbers to memorise

| What | Number |
|---|---|
| Tracked objects / working (ESA, Oct 2026) | ≈47,000 / ≈16,000 |
| Today's price per object (public contracts) | $40–93M |
| First route | 10 US, Indian and French stages; 490 days from launch (80-day climb); ≈200 kg xenon |
| Cost per removal (one route, launch included) | $12.2M (P10–P90 $11.2–15.4M) |
| Same truck, one object | ≈$97M |
| SL-8 route / Iridium route | $13.0M / $12.5M (launch included) |
| Launch | Rideshare $7,500/kg to sun-sync; dedicated rocket adds $4–7M per removal |
| Reusable truck | ≈$5.2M per object, ~50 objects, ~6 years (thruster life) |
| Price at 20% margin | ≈$15.3M |
| JPL benchmark | 113 legs, within 2.2%, r = 0.99 |
| SGP4 check | 0.06° median (SL-8), 0.30° (first route) |
| SL-8 cluster | 142 stages, ~960 km, 83° |
| Big derelicts that matter | ~500 in LEO; the worst 50 ≈ half the risk; NASA benchmark ≈ 5 a year; one reused truck ≈ 8 a year |
| FCC rules | 5-year deorbit; 0.9 disposal reliability |


---

## Hard questions from a mock judging panel (3 Dec 2026)

A business teacher, an investor and an engineer read the deck cold. These are the questions the slides don't fully answer. **[YOU DECIDE]** marks answers that need a fact or a choice only you and your advisor can supply: do not improvise those in the room.

**H1. What do I get for my $750,000?** **[YOU DECIDE]**
> Decide with your advisor before competition: a share of the company (for example "ten percent") or a note that turns into shares later. Have one sentence ready.

**H2. How did you size $750,000? You're one student.**
> "It's a first budget, and the split follows my biggest unknowns. The rocket kit gets the most because its price is my own assumption, with no public number. I don't build it myself: the money pays engineers and a spacecraft partner." **[YOU DECIDE]** who those would be.

**H3. A trip costs $122 million. Where does that come from?**
> "Not from this round. Space agencies buy with contracts paid in steps, so the customer's contract funds the truck. This $750,000 buys what I need to win that contract: a tested kit design, a partner's test-trip plan, and customers who have said yes in writing."

**H4. You say you're paid when the junk comes down. Who pays for the truck up front?**
> "The customer pays in steps as the work gets done, like agencies do today. Only the last payment for each piece waits until it's confirmed on its way down."

**H5. What's your profit?**
> "My cost is about $12.2 million a piece. At about $15.3 million a piece, one ten-pickup trip brings in about $153 million against $122 million of cost: about $31 million over sixteen months. Reusing the truck lowers the cost further."

**H6. Eight times cheaper than what?**
> "That compared my ten-pickup trip with my own one-pickup trip, $12 million against $97 million. Against real contracts at $40 to $93 million, my cost is three to seven times lower." (The "8×" label is off the slide now; don't say it.)

**H7. Removal is only about $150 million a year. Is that enough?**
> "Today that money buys two or three removals. At my price the same budgets buy about ten. Whether budgets grow is unproven, so I count real contracts, not market reports."

**H8. No law makes India remove an old rocket. Why would they pay?**
> "Nobody has signed with me yet, and I say so. All three countries have promised to cut space junk, and the US and Europe already pay $40 to $93 million a piece. I'm offering the same result for a fraction of that." **[YOU DECIDE]** add any real conversation you have had.

**H9. What if only one country signs?**
> "Then the price per piece goes up, because the truck is a fixed cost: with one pickup my estimate is $97 million. Ten pickups is what makes it work, so I'd fill a route before launching."

**H10. The arm jams at stop three. Then what?**
> "We're paid for the pieces we removed and we carry the loss on the rest. That's why a small test trip with two or three pickups comes before the ten-pickup truck."

**H11. What stops a funded company like Astroscale doing this?**
> "Nothing in the physics. They build the hardest part, the grabbing. My part is the route and the pricing that makes ten pickups cheap, so I'd rather be their partner than their rival."

**H12. The NASA contest used ordinary rocket burns; your truck is electric. What does 2.2% prove?**
> "It proves my math for how orbits drift and how big a push each hop needs. It doesn't prove the truck or the price, and I don't claim it does. The electric climb uses a standard textbook method (Edelbaum's), and I carry 10% spare fuel."

**H13. How do you steer a falling rocket to the ocean?**
> "On the first route I don't: the kit lowers the old rocket to about 250 kilometres, the air drags it down within months, and it burns up. Steering over open ocean is for extra-heavy pieces, which need a bigger kit."

**H14. How do new kits and fuel get to a reused truck?**
> "On another shared launch, as a refill pod. That's the least developed part of my plan, and my $12.2 million does not depend on it; only the $5.2 million reuse number does."

**H15. Ten days per stop to stop the spin and attach a motor: is that real?**
> "Ten days is my planning assumption. Nobody has done it yet. The first mission that tries will show real timings, and my test trip is where I'd measure it."

### Numbers to keep straight
- **Cost** per piece is $12.2M. **Price** would be about $15.3M. Don't call $12.2M the price.
- One trip: 10 pickups in 490 days (16 months). That is about **7 a year**, not 8.
- NASA check: 24.57 against 25.14 km/s of total push, **2.2% apart**. Ours is the lower one.
- The $1.1–1.6B market figure is for tracking **and** removal together.


---

## Mock judging, 14 Dec 2026 (Start-Up Business Plan rubric)

Three judges (an investor, a business teacher with no science background, a space engineer) scored the deck three times. Averages: 74, then 79, then 80 out of 100. The points still missing all come from facts only you can add:

1. **Proof a customer wants it (rubric item 3).** Every judge asked. Even one real email, call or letter from a space agency, a spacecraft company or an expert, with a name and a date, belongs on slide 9.
2. **What the investor gets for $750,000 (item 5).** A share of the company, or a note that turns into shares later. Decide it with your advisor and put one line on slide 18.
3. **Who pays for the truck before the first customer payment (item 5).** The slide says the customer pays in steps. Be ready to say what happens between signing and the first payment.
4. **Who pays for India's four old rockets (item 3).** India has never bought a removal. Either say who pays, or swap them for pieces whose owners already buy cleanups.

The question every judge ended on, in one form or another:
> "Nobody has signed, nobody has caught a spinning rocket, and the truck costs $80 million. What do I own for my $750,000, and what signed document in twelve months makes someone else pay for the rest?"

A straight answer: "You own [your terms]. In twelve months I aim to have a tested kit design, a spacecraft partner's test-trip plan, and one written letter of interest from an agency. If I don't have the letter, I don't ask for the next round."
