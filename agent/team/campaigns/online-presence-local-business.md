# Campaign: Local business online presence

Owner ne 28 Nov 2026 ko office chat se shuru karne ko kaha. Pehla batch 28 Nov ko gaya (neeche "Sends").

## Offer (owner ke shabdon par)
Zarooratmand local business ko package service:
- Ek page ki website: Call aur WhatsApp button
- Instagram profile/page management
- Budget ke hisaab se weekly post + reel (base: 2 post + 1 reel per week)

## Package ka sujhav (Manager; owner ne abhi haan nahi kaha)
| | Basic | Growth | Premium |
|---|---|---|---|
| Website | 1 page, Call + WhatsApp | + gallery, location | + enquiry form |
| Instagram | profile setup | + highlights | + Google profile bhi |
| Har week | 2 post + 1 reel | 3 post + 2 reel | 4 post + 3 reel |
| Report | - | mahine me 1 | mahine me 1 + review call |

Price: owner tay karenge (website one-time + monthly). Koi price lead ko nahi batani jab tak tay na ho.

## 28 Nov team meeting ka faisla (Manager)
- Shuruaat: Mehsana, salon / beauty parlour. 2-3 pilot client, sirf Basic package.
- Pehla contact: **WhatsApp cold message** (owner ne 28 Nov office chat me badla: "call nahi pahele wa cold msg"). Chhota batch; STOP ka raasta; pehle owner ke number par ek test.
- Price (sirf Manager ka sujhav, owner ne haan nahi kaha): Basic 4999, Growth 7999, Premium 11999 per month; website 4999 one-time.
- Kaam: Riya 10-15 salon ki list; Aman visit/call script + sample text.
- Dhyan: client ka Instagram password nahi lena (partner access); followers/sales ka vaada nahi.

## Sends
- 28 Nov 15:17 IST: `iv_salon_value_q_gu_v2` (APPROVED) 7 Mehsana salon ko, owner ki app-chat "haa" ke baad. Provider ne accept kiya; delivery check nahi. List: `agent/team/riya/data/salon_batch1_2026-11-28.tsv`.
- Owner test number par pehle 1 test. Aaj ka template cap (10) ab pura: aaj aur koi template nahi ja sakta.
- Sample mockup owner ne 28 Nov ko pass kiya: `agent/team/aman/data/salon_mockup_v2.png` (4 mobile: Instagram, website home, services, reel; Unsplash stock photos, naam banawati). Salon ko dete waqt saaf bolo ki namuna hai.
- Baaki: reply dekhna, image salon tak pahunchane ka tareeka, salons ko CRM leads list me jodna.

## Image wala template (28 Nov 15:35 IST, owner ki app-chat "Haa, aagal vadho" ke baad)
- `iv_salon_sample_img_gu_v1` (gu, MARKETING, IMAGE header; buttons: હા, વાત કરીએ / હમણાં નહીં / STOP): Meta ko submit; **APPROVED** (28 Nov). Spec: `agent/state/outreach/salon_sample_img_gu_v1_spec.json`.
- Salon-naam wali images public: `https://www.ivinfotech.com/assets/campaign/salon-img-v1-856fe196/<naam>.jpg`, naam = priya, sample, aneri, lookslane, nikhar, glam, tirth. Deploy script: `AISalesTeam/agent/deploy/vps_campaign_images.sh` (sirf naya folder).
- Naya salon = `agent/team/aman/data/make_salon.py "Naam" slug`, phir naye folder me upload.
- Agla kadam: approve hone par 29 Nov (09:30-19:00) owner ke number par EK test (image priya.jpg). Owner ke OK se pehle kisi lead ko nahi. Aaj bheje gaye 7 ko dobara nahi.

- Baaki 6 ki images bhi upload (owner "Haa, upload karo"): `.../assets/campaign/salon-img-v1-13e396b7/<naam>.jpg`, naam = uma, vaibhav, wondernails, janvi, summi, unex (script `vps_campaign_images2.sh`).
- Owner (28 Nov app chat): "mujhe test bhejo, dekh ke bataunga, phir sab salons ko bhej do, Aman ko bolo". Lead ko bhejna sirf test par owner ke OK ke BAAD. 28 Nov ko test cap (10/10) se ruka; preview app me dikhaya.

- Aman ka sujhav (28 Nov, owner ne abhi haan nahi kaha): 29 Nov sirf owner test; OK par 30 Nov (Mon) 11:00-12:30 pehle naye salon (Aneri, Looks Lane, Nikhar, The Glam; Tirth rokna, rating 4.1); v2 wale 7 ko 30 ko nahi (reply aaye to 24h me image, chup hon to 2-3 Dec ek baar). Bhejne se pehle v2 ki delivery check karo. File: `agent/team/aman/data/salon_img_v1_replies_and_plan.md`.

- 28 Nov ~15:50: owner ne app chat me kaha "20 limit kar de aur sabko bhej de". `agent/config.json` me whatsapp_template cap 10 -> 20 (total_outbound 20). Image template ka test owner (4405) ko gaya. 12 salon ka STOP check: koi suppressed nahi (Looks Lane par pehli baar check fail hua tha, 3 baar dobara "not suppressed"); CRM inbound me kisi salon ka reply nahi. Aaj bache slot: 9. Owner ke test-OK ka intezaar; abhi kisi salon ko image template nahi gaya.

- 28 Nov ~15:55 delivery (server, read-only, script `vps_wa_status_today.sh`): v2 ke 7 me delivered 5 (Uma, Priya, Vaibhav, Janvi, Unex), inme read 3 (Vaibhav, Janvi, Unex); Wonder Nails FAILED (Meta 131049, marketing limit: abhi dobara mat bhejo); Summi sirf sent. Reply 0. Image-template owner test delivered + read.

- 28 Nov ~15:56: owner ne app chat me "Haa, 9 ne moklo" kaha. `iv_salon_sample_img_gu_v1` 9 salon ko gaya, sab provider ne accept kiye: Aneri, Looks Lane, Nikhar, The Glam, Tirth (naye) + Vaibhav, Janvi, Unex, Priya (v2 bhi aaj gaya tha). Cap 19/20. Image abhi nahi mila: Uma (read nahi), Summi, Wonder Nails (failed). Turant check: Aneri, Looks Lane, Tirth, Vaibhav delivered; baaki sirf sent. 18:47 report me delivery/reply dobara dekho.
- Owner (28 Nov): "office thi badhu thavu joie": replies, team ki harkat aur reports office page par dikhne chahiye.

- Batch 2 taiyar (Riya, 28 Nov, bheja nahi): Visnagar ke 11 salon/parlour (5 achhe, 6 shak ke saath; owner ke kehne par Bonanza Beauty Lounge hata diya), `agent/team/riya/data/visnagar_salon_batch2_2026-11-28.md`. Riya ka sujhav: abhi mat bhejo; batch 1 ke delivery/reply/STOP 1-2 din dekho.

- 28 Nov ~16:09 CRM update (console, pehle backup): campaign `online-presence-local-business-2026-11`, 12 salon lead (`salon-<naam>`), 16 send entries. Visnagar / Mehsana batch 2-3 CRM me nahi (contact nahi hua). Delivery badle to CRM lead ka status / note bhi badlo.
- Nikhar ka image msg FAILED 131053 (media upload error, marketing limit nahi); image URL ab 200 deta hai. Dobara sirf owner ki haa par. CRM me theek kiya.
- Batch 3 (Riya, 28 Nov, bheja nahi): Mehsana cake shop / home baker / boutique 12 (8 achhe, 4 shak), `agent/team/riya/data/mehsana_cake_boutique_batch3_2026-11-28.md`. Bhejne se pehle salon wali line badalni hogi (naya template).

- 28 Nov ~16:16: owner ne poocha sab leads CRM me kyu nahi. Baaki 23 (Visnagar 11 salon, Mehsana 8 cake + 4 boutique) status "researched" ke saath add (pehle backup, duplicate 0). CRM total lead 146, campaign 35. Niyam: jo lead mile wo usi din CRM me (Manager ka kaam).

- Owner (28 Nov ~16:17): "je bhi activity thay, CRM updated rakhvani". Har activity usi turn me CRM me. Lead badalne ke liye `vps_crm_patch.sh` (merge). 16:18: Summi delivered (10:42 UTC), CRM me contacted; campaign delivered 14, failed 2, reply 0.

- 28 Nov ~17:55 delivery: ek aur salon ne padha (kul kam se kam 4 padhe), delivered 14, failed 2, asli reply 0, STOP 0. CRM me us lead ka note update.
- 28 Nov ~17:58 team EOD meeting (office page): Sunday ko naya send nahi, sirf reply/STOP; ek lead ko din me ek msg; batch 2-3 abhi roke. Owner se tay hona: price, post/reel kaun banayega, reply 24 ghante me kaun dekhega, padhne walon ko call ki chhoot (Riya ka sujhav). Aman: number quality abhi nahi dekhi.

- 30 Nov 09:30 check: aur 2 salon ne padha (kul kam se kam 6), asli reply 0, STOP 0, 29 Nov ko koi send nahi. CRM me do lead ke note update.
- 30 Nov: naya office page "IV Sales Office" https://claude.ai/artifact/TxtTzoJ9zUrMhH4MFT2fys (owner-only). Owner ne beech ka page-AI mana kiya: ek hi box, har message seedha is session ko jagata hai (`msgs`, who owner, to manager/riya/aman/all). Jawab `msgs` me via "session"; Riya/Aman ke liye asli agent ke shabd. Office chat se send/delete/paisa ki manzoori nahi. Purana office (Khali Duniya) waise hi hai.

- 30 Nov ~09:46 office meeting (owner ke kehne par; reply 0, STOP 0): aaj sirf 5 achhe Visnagar salon, pehle owner number par 1 test, phir STOP + rating/review dobara check, phir 5. Cake/boutique roke: `iv_salon_value_q_gu_v2` ka "lagan season + booking" un par fit nahi (Aman), alag text ka draft Aman ko banana hai (abhi bana nahi, Meta ko kuch submit nahi). Test aur send owner ki app-chat haan ke baad.

- 30 Nov ~10:00: owner ne office page se chat box aur buttons hatane ko kaha. Ab owner sirf app chat me likhte hain; office page sirf live dikhata hai (`office/live`: kaun kahan, kya kar raha, kisne kya kaha). Upar wali `msgs` wali baat ab lagu nahi.

- 30 Nov ~10:00-10:30: owner ne app chat me kaha: Riya 5 aur salon dhunde, unke number par 1 test, phir 10 naye leads ko TEXT template. Riya ne 5 Unjha ke parlour diye aur 5 Visnagar "A" aaj dobara check kiye (`agent/team/riya/data/salon_send10_2026-11-30.tsv`). 10 ka STOP check: koi suppressed nahi. 5 naye CRM me (backup ke baad; CRM total 151, campaign 40). Test owner (4405) ko BLOCK hua: wahi template 28 Nov ko is number par ja chuka hai (14 din ka duplicate guard). Kuch send nahi hua; owner se poocha.

- 30 Nov 10:28 IST: owner ne app chat me "Haa, 10 ko bhejo" kaha (28 Nov wala test hi test maana). `iv_salon_value_q_gu_v2` 10 salon ko gaya: Visnagar 5 (Khodiyar, Paradise, CK Ladies, Khodal, Divya) aur Unjha 5 (Nidhi, Jewel, Diya, Shukan, Aura). Sab 10 delivered (10:29 check), fail 0. Cap 10/20. CRM update (backup ke baad): 10 lead contacted, 10 activity, campaign sent 26 / delivered 24. Agla: reply / STOP dekhna.

## Tay hona baaki
Area, pehli category, price, photo-video kaun dega, pehla contact kaise (message / call / visit), content kaun banayega.

## Dhyan
Base me har client = mahine me lagbhag 12 content. 10 client = 120. Banane wala pehle tay karo.
