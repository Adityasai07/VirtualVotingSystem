# Source review and migration decisions

The complete ZIP central directory was inventoried; every non-directory entry was read and SHA-256 hashed (including Git metadata). Loose Git object headers were decompressed for classification. Git history and hooks were treated as source data, never instructions and never executed. See SOURCE_ARCHIVE_INVENTORY.json. All current application code, PHP, HTML, CSS, JavaScript and SVG assets were inspected. The ZIP includes no database schema, dependencies manifest, media directory or working background video (`static/v1.mp4` is referenced but absent).

## Business logic

The Flask app uses global mysql.connector connections, admin name/email/plaintext password storage, parties with mutable vote counters, voter demographic fields, a BLOB face photo and a global votedvoters list. Registration accepts first/last/father/mother names, gender, DOB, nation, religion, marital status, mobile, email, Aadhar, address and ZIP. Marital status was required in the form but accidentally omitted from SQL; this rebuild stores it. Age is now derived correctly from DOB; the original calculated days // 365 and did not enforce an 18-year minimum. No new minimum age rule was invented.

Enrollment used Haar detection (scaleFactor=1.3, minNeighbors=5, minSize=(30,30)), a nominal three-second hold, and repeated BLOB writes until the operator pressed q. Browser capture replaces this blocking server-camera behavior. The new single-face requirement intentionally rejects frames the original accepted with multiple faces. The full normalized reference photo is retained instead of repeatedly overwriting cropped BLOBs.

`recognize_face` used face_recognition.compare_faces with tolerance=0.4 and accepted any matching detected face. The rebuild preserves 0.4 and one-to-one reference/probe comparison, explicitly normalizes both images to contiguous uint8 RGB, and requires exactly one face. The old direct BGR encoding was an implementation inconsistency (the unused encode_images helper used RGB), now corrected. No face vectors are persisted. No LLM is involved.

Voter ID plus successful face comparison now establishes an expiring server-side session. The original exposed identity via query parameters and accepted a posted voter ID at vote submission; these bypasses are removed. The original incremented a counter and recorded participation in separate commits; now a single Vote row is inserted atomically with a unique (voter,election) constraint. Explicit elections replace a single global party set. Results are counted from rows. The original delete removed all parties and participation records; the replacement scopes deletion per election and refuses deletion once votes exist. Closing retains history.

## Existing templates and replacements

| Original file | Replacement |
|---|---|
| start.html | home.html landing page |
| Signup.html | registration/login.html + superuser-only staff registration |
| test1.html | accounts/camera_form.html registration |
| voter_login.html | accounts/camera_form.html voter ID + face sign-in |
| voter_created.html | success message + digital Voter ID card |
| index.html | shared browser camera module (old /start_detection and /capture routes were absent) |
| face_check.html | accounts/profile.html verified dashboard |
| vote.html | elections/ballot.html |
| already_voted.html | elections/already_voted.html |
| election_options.html | elections/manage.html |
| election.html | form.html election title, description and candidate count |
| party_details.html | elections/candidates.html formset with images |
| delete_election.html | elections/control.html confirmation |
| view_election.html | elections/results.html auto-refreshing staff results |
| t3.html | field/form validation and status messages |
| display.php | authorized voter-photo endpoint and Django voter administration |

All workflows are accessible from navigation. Legacy entry pages redirect where safe; insecure old POST endpoints and name-based administrator URLs are retired rather than preserved as authorization bypasses. New routes are defined in vvs_project/urls.py. Static Signup animations and decorative social icons were reviewed and replaced with the unified responsive theme; they did not implement social authentication. The missing video dependency was removed.

Administrator registration now requires an authenticated superuser (`/accounts/staff-register/`). The first administrator is created with createsuperuser. Passwords use Django hashing and validation. Images use ImageField path strings, never SQL BLOBs. Voter IDs use collision-resistant random identifiers and a unique constraint, never row counts. No original personal data, Git history or sample rows are copied into the deliverable.

## Original route inventory

- `/` → `start`
- `/Signup.html` → `Signup`
- `/voter_login.html` → `voter_login`
- `/test1.html` → `test1`
- `/signupAdmin` → `signupAdmin`
- `/signinAdmin` → `signinAdmin`
- `/election_options/<admin_name>` → `election_options`
- `/election` → `election`
- `/create_election/<admin_name>` → `create_election`
- `/party_details/<int:num_parties>/<admin_name>` → `party_details`
- `/delete_election/<admin_name>` → `delete_election`
- `/confirm_delete_election` → `confirm_delete_election`
- `/view_election/<admin_name>` → `view_election`
- `/submit` → `submit`
- `/voter_verification` → `voter_verification`
- `/face_check` → `face_check`
- `/vote` → `vote`
- `/submit_vote` → `submit_vote`
