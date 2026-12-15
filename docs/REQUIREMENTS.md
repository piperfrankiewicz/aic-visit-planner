  
**Art Institute of Chicago Visit Planner Technical Requirements**

This document specifies the scope and requirements of the Art Institute of Chicago (AIC) Visit Planner web application.

**1\. Project Overview & Problem Statement**

**Elevator Pitch:** AIC Visit Planner turns a list of artworks you want to see at the Art Institute of Chicago into a suggested optimized walking order and a floor-by-floor route, with your must-see pieces listed first.

**The Problem:** The museum’s collection holds roughly 120,000 works, but a visitor typically only cares about a handful and/or has limited time to visit.  The museum’s website can tell you what a piece is and which gallery it’s in, but it will not combine a personal list into a suggested visit plan.  Visitors end up looking up gallery numbers one at a time, guessing which floors to explore, and backtracking between levels to see different works.  Some works people want to see are also in storage, which they only discover upon arrival, often leading to disappointment.

**The Solution:** 

The app lets a visitor build a list of artworks either by genre or title, then automatically:

* Flags which works are currently on view and which are not  
* Maps each gallery to its floor using the museum’s own data  
* Optimizes the route by must-see priority pieces, preferred starting level, and gallery number  
* Visualizes the route on floor at a time

This program is better than the alternatives of browsing the website or using a paper map because it removes the manual cross-referencing among sources by providing all the information you need in one spot.

**2\. Target Audience & User Personas**

**Persona A:**  
*First-time visitor (low technical skills)*

A tourist with three hours in Chicago who knows she wants to see Seurat’s *A Sunday on La Grande Jette* and “something Impressionist.”  Her goal is to find an ordered route she can follow on her phone without studying a map.  Her primary use of this app is adding 4-8 artworks, tapping one button to generate her results, and screenshotting the plan.

**Persona B:**  
*Art-history instructor (moderate technical skills)*

He plans a class field trip around a theme, for example, Cubism.  His goal is to quickly collect 15-25 artworks on a theme, see which are on view, and choose a starting level that matches where the bus drops the group.  His primary use of this app is browsing by genre, narrowing the list, and setting the starting floor.

**Persona C:**  
*Repeat visitor (moderate technical skills)*

She is a member of the AIC who visits monthly and she has a specific list of works she wants to see.  Her goal is to search several specific titles, filter by artist, and prioritize a favorite to see first.  Her primary use of this app is searching by title with exact match, filtering to only works on view, and prioritizing one work she really wants to see.

**3\. User Stories**

Must-Have

1. As a visitor, I want to browse artworks by genre so that I can discover pieces without knowing their titles.  
2. As a visitor, I want to limit a genre search to works currently on view, and choose how many pieces to add, so that I only plan to visit what I can actually see.  
3. As a visitor, I want to search by artwork title so that I can add specific pieces I already have in mind.  
4. As a visitor, I want to narrow a title search by artist, exact-title match, and on-view status so that I don’t add the wrong version of a work.  
5. As a visitor, I want to see my list with each work’s image, artist, date, style, gallery, on-view status, and description so that I can confirm it’s the piece I intended.  
6. As a visitor, I want a clear message when my list exceeds 100 works so that I know to refine my search.  
7. As a visitor, I want a suggested visit order built from my list so that I can walk the museum efficiently.  
8. As a visitor, I want to name must-see titles that are visited first so that my priorities are never pushed to the end of the route.  
9. As a visitor, I want to choose which level to start on so that the route begins where I enter or where my group meets.  
10. As a visitor, I want a floor-by-floor route with numbered stops so that I can see how the route moves between levels.  
11. As a visitor, I want works that are not on view listed separately so that I don’t waste time looking for them.

Should-Have

12. As a visitor, I want to remove one work or clear my whole list so that I can fix mistakes without starting over.  
13. As a visitor, I want a friendly message when the museum’s data service is unavailable instead of crashing so that I know to try again.  
14. As a visitor, I want to print the itinerary so that I can carry it without my phone.

Could-Have

15. As a visitor, I want to save or share my list through a link so that I can open it on another device or send it to a friend.  
    

**4\. Functional Requirements**

**Data Entities**  
The system stores no persistent data on the server.  It works with the following entities:

| Entity | Where it Lives | Fields |
| :---- | :---- | :---- |
| Artwork | Fetched from AIC on demand, never stored | id, title, artist\_display, date\_display, gallery\_title, is\_on\_view, description, image\_id, style\_title |
| Saved list | Signed session cookie | artwork\_ids: ordered list of up to 100 integers |
| Gallery floor lookup | In-memory cache | gallery title → floor; gallery number → floor |
| Itinerary stop | Computed per request | step, title, artist, gallery, floor, is\_must\_see, on\_view |
| Plan preferences | URL query string | start (auto, lower, 1, 2, 3); must\_see (comma-separated text) |

**System Actions**

| The system must… | Notebook origin | Verified by |
| :---- | :---- | :---- |
| Offer exactly these genres: Gothic, Renaissance, Baroque, Impressionism, Post-Impressionism, Cubism, Surrealism, Modernism, Abstract Expressionism, Pop Art, Contemporary, Japanese. Reject any other value. | Block 2 | test\_add\_genre\_rejects\_invalid\_input\_without\_calling\_api |
| For a genre request, query AIC for works whose style matches the genre, optionally restricted to on-view works, returning 1 to 25 pieces. Reject counts outside 1 to 25\. | Block 2, fetch\_artworks\_by\_genre | test\_search\_by\_genre\_\*, test\_add\_genre\_\* |
| For a title search, require a non-empty title of at most 200 characters, fetch up to 100 candidates, and keep those whose title contains the query (case-insensitive), or equals it when “exact match” is chosen. | Block 2, fetch\_artworks\_by\_title | test\_partial\_title\_match\_is\_case\_insensitive, test\_exact\_title\_match, test\_add\_title\_rejects\_bad\_titles |
| Further filter title matches by artist (case-insensitive substring) and by on-view status when requested. | Block 2 | test\_artist\_filter, test\_only\_on\_view\_filter |
| Never store the same artwork twice in a list. | New (notebook allowed duplicates) | test\_merge\_skips\_duplicates |
| Cap the list at 100 works across both modes. A search that would exceed the cap is rejected as a whole with a message stating how many slots remain; a search that fills the list exactly to 100 is accepted. | Block 2, MAX\_ARTWORKS | test\_merge\_rejects\_whole\_search\_over\_limit, test\_merge\_allows\_filling\_to\_exactly\_the\_limit |
| Show, for every listed work: title, artist (“Unknown” if missing), date (“Unknown”), style (“Not specified”), gallery (“Not assigned”), on-view status, description with HTML removed (“No description available.” if empty), and its image (“No image available.” if none). | Block 1, display\_artworks | test\_list\_page\_shows\_cleaned\_artwork, test\_list\_page\_missing\_description\_and\_image |
| Let the visitor remove one work or clear the entire list. | New | test\_remove\_and\_clear |
| Accept a starting level of auto, lower, 1, 2, or 3 and show an error for anything else. | Block 3, VALID\_START\_FLOORS | test\_plan\_invalid\_start\_floor\_shows\_error |
| Accept must-see titles as comma-separated text. Every term must match (as a case-insensitive substring) at least one title in the list; otherwise show an error naming the unmatched terms and produce no route. | Block 3 | test\_find\_unmatched\_terms, test\_plan\_unmatched\_must\_see\_shows\_error\_and\_no\_route |
| Determine each work’s floor by exact gallery title first, then by the gallery number inside the title. Report “Floor Unknown” when neither matches, and treat off-view works as unassigned. | Block 3, infer\_floor | test\_infer\_floor\_\* |
| Order stops by: must-see first, then preferred starting level, then remaining levels in natural order (lower, 1, 2, 3, unknown), then gallery number, then original list order. | Block 3 | test\_default\_order\_is\_floor\_then\_gallery, test\_start\_floor\_preference\_goes\_first, test\_must\_see\_beats\_floor\_order |
| Present the route as a numbered list and as one card per floor (floors in the order the route reaches them), with must-see stops visually distinct, followed by a separate list of works not on view. | Block 3 numbered list \+ matplotlib map | test\_plan\_builds\_route, test\_plan\_must\_see\_first\_and\_badged |
| Keep the list across page loads using only a browser cookie; write nothing to server disk. | New (web requirement) | test\_add\_genre\_saves\_ids\_and\_redirects |
| When the AIC API is unreachable, times out, or returns invalid data, show a friendly error page with HTTP status 503 and no stack trace. | New (notebook crashed with raise\_for\_status) | test\_api\_failure\_shows\_503\_page, test\_network\_failure\_raises\_aic\_error |
| Expose GET /health returning {"status":"ok"} without calling external services. | New (Render health check) | test\_health |

**5\. Non-Functional Requirements**

**Performance**

* Pages that make no API call must respond in under 1 second on a running instance  
* The My List page must fetch all artwork details in one AIC request, regardless of list size (up to 100\)  
* The Plan page must make at most two AIC requests (artwork details plus galleries)  
* Every outbound request must time out after 15 seconds  
* On Render’s free tier, the first request after 15 idle minutes may take about one minute to respond so this is documented rather than prevented

**Security**

* SECRET\_KEY must come from an environment value and the application must refuse to start without it  
* No secrets, API keys, or personal contact details appear in source code or Git history  
* .env is git-ignored and .env.example contains placeholders only  
* All user input is validated on the server  
* Descriptions are stripped of tags before display  
* The application stores no personal data about visitors

**Usability**

* Every form control has a visible level and every artwork image has alt text  
* A visitor must be able to go from the home page to a finished itinerary in under 5 interactions per work plus one for planning

**Maintainability and Quality**

* All network calls live in one module and business rules live in pure functions that need no network  
* The automated suite (Pytest) must pass without network access, and GitHub Actions must run it on every push and pull request  
* No function should repeat logic that exists elsewhere in the codebase to increase efficiency and avoid errors when updating code in the future

**6\. Out of Scope**

These features are explicitly not built into this app version but are candidates for a future version:

1. User accounts or saving lists to a database  
2. Shareable list links or cross-device sync  
3. Walking-distance routing or true indoor navigation since ordering uses floor and gallery numbers only  
4. Timed-entry tickets, exhibitions, hours, or admission information  
5. Image downloads, social sharing, or an interactive museum floor plan  
6. Support for other museums’ APIs

**7\. Technical Stack & Architecture**

| Layer | Choice |
| :---- | :---- |
| Frontend | Server-rendered HTML (Jinja2 templates), Bootstrap 5 via CDN, one small stylesheet, one inline line of JavaScript for the slider label |
| Backend | Python 3.12, Flask 3 with the application-factory pattern, Gunicorn in production |
| Database | None. Session cookie (signed with SECRET\_KEY) holds artwork IDs |
| External APIs | Art Institute of Chicago public API (/artworks, /artworks/search, /galleries); AIC IIIF image server |

**8\. Wireframes & User Flow**

**Screen 1: Find Artworks**

\[AIC Visit Planner\]  1\. Find artworks \| 2\. My list (3) \| 3\. Plan my visit  
 \+---------------------------+  \+---------------------------+  
 \| Browse by genre       	\|  \| Search for specific works \|  
 \| Genre: \[Impressionism v\]  \|  \| Title:  \[\_\_\_\_\_\_\_\_\_\_\_\_\_\_\]  \|  
 \| Max pieces: 5 \----o-----  \|  \| Artist: \[\_\_\_\_\_\_\_\_\_\_\_\_\_\_\]  \|  
 \| \[x\] Only on view      	\|  \| \[ \] Exact title match 	\|  
 \| \[ Add artworks \]      	\|  \| \[ \] Only on view      	\|  
 \+---------------------------+  \| \[ Search & add \]      	\|  
                                \+---------------------------+

**Screen 2: My List**

My list 4/100        	\[Add more\] \[Plan my visit\] \[Clear list\]  
 \+------------------------------------------------------------+  
 \| \[image\]  The Red Armchair                              	\|  
 \|      	Artist: Pablo Picasso   Date: Dec 16, 1931    	\|  
 \|      	Style: Cubism   Gallery 394 \[On view\]         	\|  
 \|      	Description text ...          	\[Remove\]    	\|  
 \+------------------------------------------------------------+

**Screen 3: Plan My Visit**

Starting level \[auto v\]  Must-see \[red armchair\_\_\_\_\_\] \[Update route\]  
 Suggested visit order                              	\[Print\]  
  1\. The Red Armchair \- Gallery 394 (Floor 3\)  \[Must-see\]  
  2\. Hartwell Memorial Window \- Gallery 200 (Floor 2\)  
 Route by floor  
 \+ Floor 3 \----------------------------------------------+  
  \|  (1) The Red Armchair / Gallery 394                	\|  
 \+ Floor 2 \----------------------------------------------+  
  \|  (2) Hartwell Window / Gallery 200  \--\>  (3) ...   	\|  
 Not currently on view (skip in-gallery): ...

**Screen 4: Error page.** A centered heading, one sentence explaining the problem, and a “Back to start” button.

**Primary user flow:** Open app → add works by genre and/or title (repeat) → review My List (remove mistakes) → Plan my visit → set starting level and must-see titles → read route and floor map → print.