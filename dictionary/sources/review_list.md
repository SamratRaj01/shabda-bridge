# Seed dictionary review list (O3.1)

Pairs from `ne_en_seed.txt` that need your decision. Everything else in the 1,053 pairs I read and found acceptable.
`ne_en_seed.txt` is unchanged; nothing is applied until you answer. Full per-pair data: `seed/seed_audit.tsv`.

"Neighbours" = the closest Nepali words to that word in the embedding file, i.e. how the news corpus actually uses it.
That is the evidence for the corpus sense, not a dictionary.

## A. I recommend dropping from the dictionary (2)
| Pair | Why | Your call |
|---|---|---|
| कपाल = forehead | Neighbours are दाह्री केश रौं (beard, hair). कपाल = hair; forehead is निधार. `कपाल = hair` is already in the file. | drop / keep |
| हलो = hello | Neighbours are जोत्ने जोते (ploughing). In this corpus हलो means plough; the greeting is not what the vector holds. | drop / keep |

## B. Correct in a dictionary, but the corpus uses the word as a name or another sense (8)
These add noise if used for training, and make the test unfair. Recommend: remove from the dictionary (or from training only).
| Pair | Corpus sense (neighbours) |
|---|---|
| सिंह = lion | surname Singh (गुप्ता शाह श्रेष्ठ) |
| लाल = red | personal name (गिरिशचन्द्र झा ठाकुर) |
| जवान = young, जवान = youth | security personnel (हवल्दार असई निरिक्षक); closest English is probably "soldier" |
| रेशम = silk | personal name (रेशमलाल तेजुलाल) |
| वसन्त = spring | personal name (बसन्त रत्ननिधि विनोद) |
| शरद = autumn | personal name (बसन्त दीपेन्द्रसिंह) |
| बुढा = old | surname (बुढामगर खत्री रावत) |

## C. English side needs fixing (3)
| Pair | Problem | Suggested |
|---|---|---|
| रङ = Colour | capitalised British spelling | colour |
| थिएटर = Theatre | capitalised | theatre |
| व्रत = fast | meaning is right (उपवास निराहार) but the English vector for "fast" is speed | fasting |

## D. Low-confidence, your judgement (11)
| Pair | Issue |
|---|---|
| साग = vegetable | neighbours mix SAG Games (एसियाड गेम्स ओलम्पिक) and greens (मुला गाँजर); suggest greens, or drop |
| तिहार = festival | Tihar is one specific festival (neighbours दशैं चाडपर्व) |
| श्रीमान = husband | also Mr / sir |
| हेड = head | neighbours ट्रेभिस क्रस टेल कर्नर: sports / names, sense unclear |
| प्रधानमन्त्री = premier | normal translation is the phrase prime_minister |
| बाजा = instrument | musical instrument; "instrument" is vague |
| पण्डित = scholar | also priest |
| श्रीमती = Mrs | title token; Mrs / Mrs. variants |
| चाइना = China | transliteration duplicate of चीन |
| ट्वान्टी = twenty, फाइभ = five | English numbers written in Devanagari, rare in real Nepali; drop? |

## E. Phrase targets (4)
हङकङ = Hong_Kong, श्रीलंका = Sri_Lanka, न्युयोर्क = New_York, उपराष्ट्रपति = vice_president.
The English candidate filter rejects phrases (single-word scope), so these four answers can never be returned.
Recommend: keep in the dictionary for training, exclude from the test set. Alternatively allow phrases as outputs.

## F. Kept, with a note (3), no action needed
अवकाश = retirement (I first suspected this was wrong; the corpus agrees with it: neighbours निवृत्तिभरण पेन्सन सेवानिवृत्त).
फारम = form (I first suspected farm; neighbours आवेदक दरखास्त आवेदन say application form).
ट्रम्प = Trump (Nepali side fine; low alignment rank comes from the 2013 English vectors).
