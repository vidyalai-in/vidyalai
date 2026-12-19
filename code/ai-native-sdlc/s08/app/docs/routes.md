# Routes

| Route | Who | What |
|---|---|---|
| `POST /members` | staff | Add a member |
| `GET /members/{id}` | the member, staff | A member and what they owe |
| `GET /members/{id}/loans` | the member, staff | Open loans |
| `GET /members/{id}/holds` | the member, staff | Open holds |
| `GET /members/{id}/fines` | the member, staff | Fines |
| `POST /copies` | staff | Add a copy |
| `GET /copies/{id}` | anyone signed in | A copy and its status |
| `POST /loans` | the member, staff | Borrow a copy |
| `GET /loans/{id}` | the member, staff | A loan |
| `POST /loans/{id}/return` | staff | Return a copy |
| `POST /holds` | the member, staff | Place a hold |
| `DELETE /holds/{id}` | the member, staff | Cancel a hold |
| `POST /fines/{id}/pay` | staff | Record a payment |
