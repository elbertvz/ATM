# User Manual — Audio-to-Minutes (ATM)

> **ATM** converts audio files, video files, or text documents into speaker-labeled transcripts and, optionally, generates meeting minutes with artificial intelligence. All processing happens on the local server — no multimedia file is sent to the cloud.

---

## Table of Contents

1. [Accessing the application](#1-accessing-the-application)
2. [Creating an account](#2-creating-an-account)
3. [Signing in](#3-signing-in)
4. [Recovering your password](#4-recovering-your-password)
5. [Configuring Hugging Face](#5-configuring-hugging-face)
6. [Configuring Ollama](#6-configuring-ollama)
7. [Main interface](#7-main-interface)
8. [Uploading and processing a file](#8-uploading-and-processing-a-file)
9. [Processing configuration](#9-processing-configuration)
10. [Starting the process](#10-monitoring-the-process)
11. [Email notifications](#11-email-notifications)
12. [Frequently asked questions and troubleshooting](#12-frequently-asked-questions-and-troubleshooting)

---

## 1. Accessing the application

Access it from any browser at:

```
http://10.22.10.174:5001/
```

The application is compatible with Google Chrome, Firefox, Microsoft Edge, and Safari.

---

## 2. Creating an account

Only email addresses with the **@infinite.com** domain can be registered. If you try to register another domain, the system will reject the registration.

**Steps:**

1. Go to the application URL. If you do not have an active session, you will be redirected to the registration/login page.
2. Complete the form with:
   - **Email address** (must be `@infinite.com`)
   - **Password**
   - **Confirm password** (must match exactly)
3. Click **Create Account**.

![Registration page](029.png)

4. A confirmation email will be sent to the address entered. You must click the activation link that arrives by email.

> ⚠️ The confirmation link expires in **24 hours**. If it is not confirmed within that time, you will need to request a new one.

5. Once the account has been confirmed, you can sign in.

---

## 3. Signing in

On the login page, enter:
- **Email address**
- **Password**

If the credentials are incorrect, the message *"Invalid email or password"* will appear. If the account has not been confirmed by email, *"Please confirm your email first"* will appear.

---

## 4. Recovering your password

If you forget your password:

1. On the login page, click **"Forgot password"**.
2. Enter the account email address.
3. The system will send a reset link (regardless of whether the email exists or not, for security).
4. Click the link in the email and enter the new password twice.

> ⚠️ The reset link expires in **30 minutes**.

---

## 5. Configuring Hugging Face

Hugging Face is the platform that hosts the speaker diarization models (`pyannote/speaker-diarization-3.1` and `pyannote/segmentation-3.0`). An access token is required so the application can download and use them.

This process is performed **only once** per user.

### 5.1 Create a Hugging Face account

Go to: [https://huggingface.co/join](https://huggingface.co/join)

![Hugging Face home page](001.png)

Complete the form, accept the terms and conditions, and create the account.

![Complete the profile](004.png)

A confirmation email will arrive. Click the link to activate the account.

![Confirmation email](005.png)

---

### 5.2 Accept access to the `speaker-diarization-3.1` model

Once inside Hugging Face, search for `speaker-diarization-3.1` in the search bar.

![Model search](006.png)

![Model page](007.png)

The model requires accepting its terms of use. Click **"Agree and access repository"**.

![Accept repository access](008.png)

Complete the form with any required information (name, organization, intended use) and confirm.

![Complete form](009.png)

---

### 5.3 Accept access to the `segmentation-3.0` model

Repeat the same process for the `segmentation-3.0` model. This is an auxiliary model that `speaker-diarization-3.1` uses internally — **both must be approved**.

![segmentation-3.0 page](010.png)

Complete the form and accept access.

![Accept segmentation-3.0](011.png)

---

### 5.4 Generate the access token

Go to: [https://huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)

![Access Tokens page](013.png)

Click **"New token"**.

![Create new token](015.png)

Assign a descriptive name to the token (for example, `atm-app`) and select the **read** type — only read permissions are needed.

Click **"Create token"**.

![Token name and creation](016.png)

> ⚠️ **VERY IMPORTANT:** The token is shown **only once**. Copy it and store it in a safe place before closing the window. Once closed, there is no way to see it again — it can only be disabled and a new one created.

---

### 5.5 Enter the token in the application

In the main ATM interface, paste the token into the **"Hugging Face Token"** field.

![Hugging Face Token field](017.png)

The field will validate the token in real time:
- ✅ Green: valid format (starts with `hf_` and has at least 20 characters)
- ❌ Red: invalid format

The token is saved in the user's account for future sessions — it is not necessary to enter it every time.

> If the token is compromised, disable it in Hugging Face, create a new one, and enter it again in the application.

---

## 6. Configuring Ollama

Ollama is required **only if you want to generate minutes with artificial intelligence**. If you only need the transcript, this step can be skipped.

### 6.1 Create an Ollama account

Go to: [https://ollama.com/](https://ollama.com/)

In the hamburger menu (three lines in the top-right corner), select **Sign In** if you already have an account, or **Sign Up** to create one.

![Ollama menu](018.png)

![Ollama Sign In](019.png)

![Ollama Sign Up](020.png)

---

### 6.2 Generate the API Key

Go to: [https://ollama.com/settings/keys](https://ollama.com/settings/keys)

Click **"New API Key"**, enter a descriptive name, and confirm.

![API Keys section](021.png)

![Create API Key](022.png)

> ⚠️ Like the Hugging Face token, the API Key is shown **only once**. Copy it and store it before closing the window.

![Generated API Key](023.png)

---

### 6.3 Enter the API Key in the application

In the main interface, check the **"Generate Minutes with AI"** box to enable the Ollama fields. Then paste the API Key into the **"Ollama Token"** field.

The token is saved in the user's session for future queries.

---

## 7. Main interface

Once signed in, the main screen displays the following sections:

| Section | Description |
|---|---|
| **Upload File** | Drag-and-drop or file selection upload area |
| **Configuration** | Processing parameters (models, tokens, template) |
| **Process file** | Button to start the process |
| **Execution Log** | Real-time process log |
| **Download Results** | Generated files available for download |
| **My Files** | User file history |

The active user's email and the **Logout** button are shown in the top-right corner. There is also a language selector: 🇺🇸 English / 🇪🇸 Spanish.

---

## 8. Uploading and processing a file

### 8.1 Accepted file types

| Type | Extensions | Note |
|---|---|---|
| **Video** | `.mp4`, `.avi`, `.mov`, `.mkv`, `.flv`, `.wmv`, `.webm` | Audio is extracted first |
| **Audio** | `.wav`, `.mp3`, | Faster processing than video |
| **Documents** | `.docx`, `.md`, `.txt` | Skip extraction and diarization |

**Maximum size:** 5 GB per file.

### 8.2 Upload the file

Drag the file directly into the upload area, or click it to open the file picker.

![File upload area](025.png)

Once the file is selected, its name will be displayed. To change it, click the **×** button and select another one.

### 8.3 Processing speed by file type

The application automatically detects which stage of the flow to start from based on the file type:

```
Video  →  Extract audio  →  Diarize  →  Transcribe  →  [Minutes]
Audio  →                    Diarize  →  Transcribe  →  [Minutes]
Document →                                             Minutes (if applicable)
```

> Videos take longer because they include audio extraction. Documents are the fastest because they go directly to minutes generation.

---

## 9. Processing configuration

### 9.1 Whisper model

Select the speech-to-text transcription model.

![Whisper model selector](026.png)

| Model | Speed | Accuracy | Recommended for |
|---|---|---|---|
| **tiny** | Very fast | Basic | Quick tests |
| **base** | Fast | Good | General use (default) |
| **small** | Moderate | Better | Clear recordings |
| **medium** | Slow | High | Important meetings |
| **large** | Very slow | Maximum | Maximum accuracy |

> Regardless of the selected model, the quality of the original audio is the most determining factor in the result. A `base` model with a good recording can outperform a `large` model with poor audio.

---

### 9.2 Hugging Face Token

Required field for audio and video files. See [Section 5](#5-configuring-hugging-face) to obtain it.

The visual indicator confirms whether the token has a valid format:
- ✅ **Green:** correct format
- ❌ **Red:** incorrect format (must start with `hf_`)

---

### 9.3 Generate minutes with AI

Check the **"Generate Minutes with AI"** box to enable automatic minutes generation. Checking this box will enable the following fields:
- Ollama Token
- AI model
- Minutes template

If it is not checked, the application only produces the transcript.

---

### 9.4 AI model for minutes

With the minutes box checked, select the language model:

![AI model selector](028.png)

| Model | Size | Characteristics |
|---|---|---|
| **Qwen3-VL** | 235B | Default; excellent quality/speed balance |
| **GPT-OSS** | 120B | Fast alternative |
| **Llama 3.2** | 90B | Meta open-source model |
| **Mistral Large** | 123B | High capability in multiple languages |

The **Qwen3-VL 235B** model is sufficient for generating minutes in most cases.

---

### 9.5 Minutes template

With minutes enabled, you can choose a template from the library or upload your own.

#### Template library

![Template library](027.png)

| Template | Ideal for |
|---|---|
| Free Format - General Meeting | Generic meetings without a defined structure |
| Free Format - Retrospective | Team retrospectives |
| Free Format - Vendor/Partner | Meetings with vendors or partners |
| Manager - One-on-One | 1:1 conversations between a leader and a team member |
| Manager - Team Sync | Team synchronization with a leader |
| Dev - Sprint Planning | Agile sprint planning |
| Dev - Technical Design | Technical design reviews |
| BA - Requirements Gathering | Requirements gathering |
| BA - Stakeholder Review | Reviews with stakeholders |
| Data Eng - Pipeline Review | Data pipeline reviews |
| Data Viz - Dashboard Review | Dashboard reviews |
| DevOps - Change Deployment | Deployment planning |
| DevOps - Incident Postmortem | Post-incident analysis |

When a template is selected, the **"Show Preview"** button appears so you can review its structure before using it.

#### Custom template

If none of the library templates fit, you can upload your own `.txt` or `.md` file in the **"Custom Minutes Template File"** field.

> ⚠️ A custom template has **priority** over the library selection. If a file is uploaded, that file will be used regardless of what is selected in the list.

---

### 9.6 Notification emails

The application always sends notifications to the active user's email. Additionally, more recipients can be added:

1. Type the additional email in the **"Additional email"** field.
2. Click **"Add Email"**.
3. The email appears as a removable tag next to the main email.
4. To remove it, click the **×** on the tag.

> ⚠️ Only email addresses with the **@infinite.com** domain can be added as additional recipients. This is for confidentiality — meeting transcripts may contain sensitive information.

---

## 10. Monitoring the process

### 10.1 Start the process

Once everything is configured, click **"Process file"**.

The button will be enabled only when:
- A file is selected
- The Hugging Face token has a valid format (for audio/video files)

### 10.2 Processing queue

The application can process **up to 2 jobs simultaneously**. If 2 are already in progress when a file is submitted, the job enters a FIFO queue and its position is shown. This information also arrives by email.

---


## 11. Email notifications

The application sends automatic emails at three moments:

| Event | Subject | Content |
|---|---|---|
| **Process start** | `Audio-to-Minutes: Processing started for {file}` | Start confirmation and queue position |
| **Successful process** | `Audio-to-Minutes: {file} processed successfully` | Success message + attachments (if they are < 20 MB) |
| **Process error** | `Audio-to-Minutes: Processing failed for {file}` | Error description |

If the result files exceed **20 MB**, the success email will include download links instead of attachments.

The recipients are always the active user's email plus any additional email added before starting the process.

> If minutes will be created for a meeting, it is recommended to copy the other participants. This way everyone receives the results without needing forwards, and server usage is optimized by avoiding processing the same audio twice.

---

## 12. Frequently asked questions and troubleshooting

### The Hugging Face token appears in red

- Verify that the token starts with `hf_`
- It must have at least 20 characters
- Do not use the example token that appears as a placeholder
- If the token was copied with spaces, delete it and paste it again

### The process failed — what should I do?

1. Review the **Execution Log** to see the specific error message
2. Verify that the file is not damaged or corrupted
3. Make sure you have accepted both models in Hugging Face: `speaker-diarization-3.1` and `segmentation-3.0`
4. Try a smaller file to rule out resource issues
5. If the error persists, resubmit the file or contact the administrator

### The account confirmation email did not arrive

- Check the spam or junk folder
- The link expires in 24 hours — if that time has already passed, try registering again

### I am not receiving email notifications

- Verify that the account email is spelled correctly
- Check the spam folder
- The notification email is `tools-infinitechcr@finplatechcr.com` — add it to trusted contacts

### Can I process multiple files at the same time?

Yes. The application accepts up to **2 simultaneous jobs** in total (across all users). If 2 are already in progress, the job will enter the queue and start automatically when capacity is available.

### The transcript did not separate the speakers well

The quality of diarization depends mainly on:
- **Audio clarity:** microphones close to the speaker produce better results
- **Voice overlap:** if several people speak at the same time, separation is less accurate
- **Number of speakers:** the more participants there are, the harder separation becomes

To improve results, record in an environment with little background noise and avoid participants speaking simultaneously.

### Do I need to enter my tokens every time I log in?

No. The Hugging Face and Ollama tokens are saved in the user's account. They only need to be entered again if new tokens are created (for example, due to a security compromise).

---
