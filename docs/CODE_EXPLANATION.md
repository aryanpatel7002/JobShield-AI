# Code walkthrough · English and Hinglish

## Follow one offer

Suppose a recruiter writes “Pay ₹1000 for registration.” The form passes the text to predict. The rules find a payment request worth 65 points. The classifier can independently add 30. So this example scores either 65 or 95, both High. A report includes the reason and action. A database row is added only if local saving was enabled and the applicant selected it.

Agar message mein “Pay ₹1000 for registration” ho, payment rule 65 points deta hai. Model alag se text dekhta hai. Suspicious prediction par 30 aur points judte hain. Final score probability nahi hai. Save option select karne par hi summary database mein jaati hai.

## Input, training and inference

| File | English | Hinglish |
| --- | --- | --- |
| src/__init__.py | Marks src as a package. | Python ko batata hai ki src ek package hai. |
| src/config.py | Holds file paths, seed, weights and category cutoffs. | Saari common settings ek jagah hain. |
| src/prepare_data.py | read_data finds or downloads the CSV. validate checks columns and labels. prepare removes blank or repeated data. groups links similar texts. | CSV check hoti hai. Similar ads ek group mein jaate hain taaki test mein training ki copy na aaye. |
| src/preprocessing.py | clean normalizes Unicode, HTML and spacing. combine joins approved fields. model_text replaces money amounts and email addresses with tokens. | Text saaf hota hai, par no aur never jaise words bachte hain. Rules ko original currency bhi milti hai. |
| src/train_model.py | split separates groups. train fits four pipelines. scores reads margins or class estimates. evaluate measures errors and selects the validation F1 cutoff. | Training se model seekhta hai. Validation se best model aur cutoff chunte hain. Test final check hai. |
| src/predict.py | load_model verifies hashes and caches the trusted pipeline. predict validates input and calls rules, model and explanation functions. | File match na ho toh sirf rules chalte hain. Prediction aur warnings alag dikhte hain. |
| src/risk_engine.py | indicators searches regular expressions. negated checks surrounding words. assess adds each category once. category maps points to a level. | Ek hi fee baar baar likhne par points repeat nahi hote. No fee aur pay a fee ka matlab alag hai. |
| src/explain.py | contributions ranks signed feature products by absolute size. For Naive Bayes the weight is a difference in log likelihoods. | Word ka TF-IDF uske model weight se multiply hota hai. Sign se direction samajh aati hai. |

## Algorithms in simple terms

TF-IDF assigns a number to a word or word pair. A feature present everywhere usually carries less distinguishing information. The pipeline learns vocabulary on training rows alone. Logistic regression combines weights through a sigmoid. Naive Bayes compares class-specific term likelihoods. Linear SVM learns a boundary and scores which side a posting falls on. A dummy model supplies a majority reference.

TF-IDF common words ka importance kam karta hai. Logistic regression weighted sum se estimate banata hai. Naive Bayes dono classes mein words ki likelihood compare karta hai. SVM boundary seekhta hai. Validation par fraud F1 se decide hota hai kaunsa model use karna hai.

## Interface and storage

| File | English | Hinglish |
| --- | --- | --- |
| app.py | Shows the shield, entry buttons, examples and recent local counts. | Home se text ya PDF scan shuru hota hai. |
| src/ui.py | setup applies the theme. scanner collects values. show_result draws the gauge and findings. filtered applies date and risk filters. | Common UI yahan hai. Button click par analysis hota hai, har refresh par save nahi hota. |
| pages/1_Scan_Job.py | reset clears fields or loads an example. | Sample load aur form clear yahan hote hain. |
| pages/2_Upload_PDF.py | Reads the upload in memory and opens an editable preview. | PDF ka text pehle check aur edit kar sakte hain. |
| src/pdf_parser.py | Reads PDF text and uses local OCR for photos and scanned PDF pages. | Photo ya scan ka text OCR se milta hai. Amount aur date check karein. |
| src/report_generator.py | report wraps escaped text and draws a PDF with embedded Unicode fonts. | Report memory mein banti hai. Sensitive matches copy nahi hote. |
| src/database.py | connect creates the table. save inserts one summary. history selects by UTC dates and level. delete removes one ID. clear removes all records. | SQL placeholders values ko query se alag rakhte hain. Clear karne se pehle UI confirmation leta hai. |
| pages/3_Analytics.py | Aggregates saved summaries for Plotly charts. | Charts sirf saved scans se bante hain. |
| pages/4_History.py | Filters, exports and deletes saved summaries. | Selected records CSV mein download kar sakte hain. |
| pages/5_Model_Performance.py | Reads measured validation and test results. | Training ke results aur user ke scans alag hain. |
| pages/6_About.py | Explains limitations and point weights. | Score ki limits aur use samjhata hai. |

## Tests and lab work

- **test_preprocessing.py** checks cleaning, grouping and schema. Data split se pehle input check hota hai.
- **test_risk_engine.py** runs synthetic challenges, repeated phrases and boundaries. Har rule ka expected result check hota hai.
- **test_prediction.py** checks empty input, fallback and real artifacts. Model na mile toh bhi scanner chalna chahiye.
- **test_database.py** exercises a temporary database. Real history change nahi hoti.
- **test_pdf_parser.py** covers extraction, restrictions and report text. Invalid file par helpful error milna chahiye.
- **test_app.py** visits pages and checks saving across reruns. Ek click par ek summary banti hai.
- **exploratory_analysis.ipynb** examines labels, categories, missingness and language. Graphs se dataset ki problems samajh aati hain.


## Applicant guidance update

- **src/guidance.py** decides when to withhold points and builds the verification checklist. Agar details kam hain toh score nahi milega. Payment ya OTP ki demand par warning phir bhi dikhegi.
- **pages/7_How_It_Works.py** explains five possible outcomes. Review ka matlab hai ki model ko concern mila, par kisi major rule ne confirm nahi kiya.
- **tests/test_indian_offers.py** exercises 52 synthetic recruitment messages and checks PDF behavior. Yeh test examples training mein use nahi hote.
- Analytics excludes missing scores from averages. Unscored cases ko zero maan kar average kam nahi kiya jaata.

## Document uploads

- **src/documents.py** routes each validated format. DOCX text comes from XML and legacy DOC uses Antiword. File ka type aur size check hota hai.
- **src/setup_ocr.py** installs verified language packs locally. Setup ek baar chalana hai.
- **tests/test_uploads.py** checks photos, scans, Word, size limits and edits. Tests mein sirf synthetic files use hoti hain.
