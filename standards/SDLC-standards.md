# Software Development Life Cycle (SDLC) Standards

## 1. Version Control & Branching Strategy



* **Main Branch (`main`):** Production-ready history. No direct commits allowed. Merges only from release branches.


* **Develop Branch (`develop`):** Primary integration branch. Must remain stable.


* 
**Feature Branches:** Created from `develop` for new features/bug fixes.


* **Branch Naming Convention:**
* Format: `feature/TICKET-ID-short-description` 


* Example: `feature/PROJ-123-add-user-authentication` 





## 2. Coding Standards



### 2.1 Naming Conventions

* **Variables:** `camelCase` or `snake_case`. No reserved words.


* 
**Constants:** `UPPER_CASE`.


* 
**Functions:** Descriptive action names.


* 
**Classes:** `PascalCase` (e.g., `CustomerManager`).



### 2.2 Formatting

* **Indentation:** Use 2 or 4 spaces (consistent per language). No mixing tabs/spaces.


* **File Size:** Max 600–800 lines per file. Split into modules if larger.



### 2.3 Security & Best Practices

* 
**Secrets:** NEVER store passwords or API keys in code.


* 
**Standard:** Follow OWASP guidelines.


* 
**Dependencies:** Regularly update to avoid vulnerabilities.



## 3. Commit Message Standards (Conventional Commits)



* 
**Format:** `Type (scope): subject` 


* 
**Example:** `feat (auth): add password reset functionality` 


* **Allowed Types:**
* 
`feat`: New feature 


* 
`fix`: Bug fix 


* 
`docs`: Documentation only 


* 
`style`: Formatting (whitespace, etc.) 


* 
`refactor`: No bug fix, no new feature 


* 
`test`: Adding/fixing tests 


* 
`chore`: Build process/tools 





## 4. Testing Requirements



* 
**Unit Tests:** Mandatory for all new features and bug fixes.


* **Execution:** Run tests before commit. All tests must pass.


* 
**Coverage:** Maintain minimum project code coverage (e.g., 70%).



## 5. Code Review & Pull Requests (PR)



* 
**Target:** PRs must target `develop` branch.


* 
**Description:** Include link to Ticket/Task and summary of changes.
