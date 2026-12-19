/* AgroNest bilingual UI
 * English <-> Tamil switcher. The selected language is saved in localStorage.
 * Product names, crop/disease names and user-entered data are not translated.
 */
(function () {
    "use strict";

    const translations = {
  "Analysis Results": "பகுப்பாய்வு முடிவுகள்",
  "Original Upload": "அசல் பதிவேற்றம்",
  "AI Detection": "AI கண்டறிதல்",
  "Detected Conditions:": "கண்டறியப்பட்ட நிலைகள்:",
  "No diseases detected. The plant appears healthy!": "நோய்கள் எதுவும் கண்டறியப்படவில்லை. தாவரம் ஆரோக்கியமாக உள்ளது!",
  "Analyze Another Image": "மற்றொரு படத்தைப் பகுப்பாய்வு செய்க",
  "Upload Leaf Image": "இலைப் படத்தைப் பதிவேற்றவும்",
  "Run AI Analysis": "AI பகுப்பாய்வை இயக்கவும்",
  "Supported formats: JPG, JPEG, PNG": "ஆதரிக்கப்படும் வடிவங்கள்: JPG, JPEG, PNG",
  "My Order History": "எனது ஆர்டர் வரலாறு",
  "Back to Shop": "கடைக்குத் திரும்பு",
  "Order Date": "ஆர்டர் தேதி",
  "Items Purchased": "வாங்கிய பொருட்கள்",
  "Total Amount": "மொத்த தொகை",
  "Status": "நிலை",
  "Qty: {{ item.quantity }}": "அளவு: {{ item.quantity }}",
  "No orders found": "ஆர்டர்கள் எதுவும் இல்லை",
  "You haven't placed any orders yet.": "நீங்கள் இதுவரை எந்த ஆர்டரையும் செய்யவில்லை.",
  "Start Shopping": "ஷாப்பிங்கைத் தொடங்குங்கள்",
  "Your Shopping Cart": "உங்கள் ஷாப்பிங் கார்ட்",
  "Product": "பொருள்",
  "Price": "விலை",
  "Quantity": "அளவு",
  "Total": "மொத்தம்",
  "Remove": "நீக்கு",
  "Update Quantity": "அளவைப் புதுப்பிக்கவும்",
  "Continue Shopping": "ஷாப்பிங்கைத் தொடருங்கள்",
  "Order Summary": "ஆர்டர் சுருக்கம்",
  "Subtotal": "துணை மொத்தம்",
  "Shipping": "டெலிவரி",
  "Free": "இலவசம்",
  "Grand Total": "மொத்த இறுதி தொகை",
  "Proceed to Checkout": "செக்அவுட்டிற்குச் செல்லவும்",
  "Secure Checkout": "பாதுகாப்பான செக்அவுட்",
  "Your cart is currently empty": "உங்கள் கார்ட் தற்போது காலியாக உள்ளது",
  "Dashboard": "டாஷ்போர்டு",
  "Shop": "கடை",
  "Orders": "ஆர்டர்கள்",
  "Cart": "கார்ட்",
  "Predict": "கண்டறிதல்",
  "Logout": "வெளியேறு",
  "Login": "உள்நுழைவு",
  "Search seeds, tools...": "விதைகள், கருவிகளைத் தேடுங்கள்...",
  "Admin Dashboard": "நிர்வாக டாஷ்போர்டு",
  "Manage your inventory and store settings": "உங்கள் இருப்பு மற்றும் கடை அமைப்புகளை நிர்வகிக்கவும்",
  "View Customer Orders": "வாடிக்கையாளர் ஆர்டர்களைப் பார்க்கவும்",
  "Add New Product": "புதிய பொருளைச் சேர்க்கவும்",
  "Product Name": "பொருளின் பெயர்",
  "Price (₹)": "விலை (₹)",
  "Description": "விளக்கம்",
  "Product Image": "பொருளின் படம்",
  "Save Product": "பொருளைச் சேமிக்கவும்",
  "Current Inventory": "தற்போதைய இருப்பு",
  "Image": "படம்",
  "Actions": "செயல்கள்",
  "Edit": "திருத்து",
  "Delete": "நீக்கு",
  "Edit Product": "பொருளைத் திருத்து",
  "Save Changes": "மாற்றங்களைச் சேமிக்கவும்",
  "Cancel": "ரத்து செய்",
  "Back to Dashboard": "டாஷ்போர்டுக்குத் திரும்பு",
  "Customer Orders": "வாடிக்கையாளர் ஆர்டர்கள்",
  "Customer": "வாடிக்கையாளர்",
  "Date": "தேதி",
  "Ordered Items": "ஆர்டர் செய்யப்பட்ட பொருட்கள்",
  "Total Payable:": "செலுத்த வேண்டிய மொத்தம்:",
  "PAID": "செலுத்தப்பட்டது",
  "Next": "அடுத்து",
  "Prev": "முந்தையது",
  "Page {{ page }} of {{ total_pages }}": "பக்கம் {{ page }} / {{ total_pages }}",
  "No orders have been placed yet.": "இதுவரை எந்த ஆர்டரும் செய்யப்படவில்லை.",
  "No products added yet. Use the form above to add your first product.": "இதுவரை பொருட்கள் எதுவும் சேர்க்கப்படவில்லை. முதல் பொருளைச் சேர்க்க மேலுள்ள படிவத்தைப் பயன்படுத்தவும்.",
  "No products found matching your search.": "உங்கள் தேடலுக்கு பொருத்தமான பொருட்கள் எதுவும் இல்லை.",
  "Latest Products": "சமீபத்திய பொருட்கள்",
  "Quality Agriculture Products": "தரமான விவசாயப் பொருட்கள்",
  "Seeds, Fertilizers, and Tools delivered to your farm.": "விதைகள், உரங்கள் மற்றும் கருவிகள் உங்கள் பண்ணைக்கு வழங்கப்படும்.",
  "View All Products": "அனைத்து பொருட்களையும் பார்க்கவும்",
  "Add to Cart": "கார்ட்டில் சேர்க்கவும்",
  "Please login to your account": "உங்கள் கணக்கில் உள்நுழையவும்",
  "Welcome Back": "மீண்டும் வரவேற்கிறோம்",
  "Username": "பயனர் பெயர்",
  "Password": "கடவுச்சொல்",
  "Secure Login": "பாதுகாப்பான உள்நுழைவு",
  "Don't have an account?": "கணக்கு இல்லையா?",
  "Register Now": "இப்போது பதிவு செய்யுங்கள்",
  "Already have an account?": "ஏற்கனவே கணக்கு உள்ளதா?",
  "Login here": "இங்கே உள்நுழையவும்",
  "Create Account": "கணக்கை உருவாக்கவும்",
  "Choose Username": "பயனர் பெயரைத் தேர்ந்தெடுக்கவும்",
  "Choose Password": "கடவுச்சொல்லைத் தேர்ந்தெடுக்கவும்",
  "Mobile Number (For Alerts)": "மொபைல் எண் (அறிவிப்புகளுக்கு)",
  "Join FarmKart to start purchasing": "வாங்கத் தொடங்க FarmKart-ல் சேருங்கள்",
  "Plant Disease Predictor": "தாவர நோய் கண்டறிதல்",
  "Upload an image of a plant leaf to automatically detect diseases using our advanced AI model.": "எங்கள் மேம்பட்ட AI மாதிரியைப் பயன்படுத்தி தாவர நோய்களை தானாகக் கண்டறிய இலைப் படத்தைப் பதிவேற்றவும்.",
  "Change Image (Optional)": "படத்தை மாற்றவும் (விருப்பம்)",
  "Current Image": "தற்போதைய படம்",
  "Leave blank to keep the current image.": "தற்போதைய படத்தை வைத்திருக்க காலியாக விடவும்.",
  "Card Holder Name": "கார்டு வைத்திருப்பவரின் பெயர்",
  "Card Number": "கார்டு எண்",
  "Expiry Date": "காலாவதி தேதி",
  "CVV": "CVV",
  "256-bit SSL Encrypted Payment": "256-bit SSL குறியாக்கப்பட்ட கட்டணம்",
  "Payment Successful!": "கட்டணம் வெற்றிகரமாக முடிந்தது!",
  "Pay ₹{{ total }}": "₹{{ total }} செலுத்தவும்",
  "Updating details for": "விவரங்களைப் புதுப்பிக்கிறது",
  "Your order has been placed successfully.": "உங்கள் ஆர்டர் வெற்றிகரமாக பதிவு செய்யப்பட்டது.",
  "Looks like you haven't added any agriculture products yet.": "நீங்கள் இன்னும் விவசாயப் பொருட்களைச் சேர்க்கவில்லை போலிருக்கிறது.",
  "Clear Search: \"{{ search_query }}\"": "தேடலை அழிக்கவும்: \"{{ search_query }}\"",
  "ID: {{ item._id }}": "ID: {{ item._id }}",
  "₹{{ item.price }}": "₹{{ item.price }}",
  "₹{{ item.total }}": "₹{{ item.total }}",
  "₹{{ order.total_amount }}": "₹{{ order.total_amount }}",
  "₹{{ product.price }}": "₹{{ product.price }}",
  "₹{{ total }}": "₹{{ total }}",
  "© 2026 AgroNest Industrial Solutions. All rights reserved.": "© 2026 AgroNest Industrial Solutions. அனைத்து உரிமைகளும் பாதுகாக்கப்பட்டவை.",
  "Please enter both username and password.": "பயனர் பெயர் மற்றும் கடவுச்சொல் இரண்டையும் உள்ளிடவும்.",
  "Invalid Credentials": "தவறான உள்நுழைவு விவரங்கள்",
  "All fields are required.": "அனைத்து புலங்களையும் நிரப்பவும்.",
  "Password must be at least 6 characters long.": "கடவுச்சொல் குறைந்தது 6 எழுத்துகள் இருக்க வேண்டும்.",
  "Username already exists": "இந்த பயனர் பெயர் ஏற்கனவே உள்ளது",
  "Registration Successful! Please Login.": "பதிவு வெற்றிகரமாக முடிந்தது! உள்நுழையவும்.",
  "Added to cart.": "கார்ட்டில் சேர்க்கப்பட்டது.",
  "Product Added": "பொருள் சேர்க்கப்பட்டது",
  "Product Updated": "பொருள் புதுப்பிக்கப்பட்டது",
  "Product deleted.": "பொருள் நீக்கப்பட்டது.",
  "Invalid product.": "தவறான பொருள்.",
  "Please choose a product image.": "பொருளின் படத்தைத் தேர்ந்தெடுக்கவும்.",
  "Please choose an image to upload.": "பதிவேற்ற ஒரு படத்தைத் தேர்ந்தெடுக்கவும்.",
  "Please enter a valid quantity.": "சரியான அளவை உள்ளிடவும்.",
  "Quantity must be a whole number of 1 or more.": "அளவு 1 அல்லது அதற்கு மேற்பட்ட முழு எண்ணாக இருக்க வேண்டும்.",
  "Please enter a valid, positive price.": "சரியான நேர்மறை விலையை உள்ளிடவும்.",
  "Product name and description are required.": "பொருளின் பெயரும் விளக்கமும் அவசியம்.",
  "Your request could not be processed. Please try again.": "உங்கள் கோரிக்கையைச் செயல்படுத்த முடியவில்லை. மீண்டும் முயற்சிக்கவும்.",
  "That page or item could not be found.": "அந்த பக்கம் அல்லது பொருளைக் கண்டுபிடிக்க முடியவில்லை.",
  "That file is too large. Please upload an image under 10 MB.": "அந்த கோப்பு மிகவும் பெரியது. 10 MB-க்கு குறைவான படத்தைப் பதிவேற்றவும்.",
  "Unsupported file type. Please upload a PNG, JPG, or JPEG image.": "ஆதரிக்கப்படாத கோப்பு வகை. PNG, JPG அல்லது JPEG படத்தைப் பதிவேற்றவும்.",
  "AI Model is currently offline. Please contact the administrator.": "AI மாதிரி தற்போது செயல்பாட்டில் இல்லை. நிர்வாகியைத் தொடர்புகொள்ளவும்.",
  "A treatment reminder SMS will be sent to your mobile in 2 days.": "சிகிச்சை நினைவூட்டல் SMS 2 நாட்களில் உங்கள் மொபைலுக்கு அனுப்பப்படும்.",
  "That product is no longer available.": "அந்த பொருள் தற்போது கிடைக்கவில்லை.",
  "Recommended Products for Detected Disease": "கண்டறியப்பட்ட நோய்க்கான பரிந்துரைக்கப்பட்ட பொருட்கள்",
  "Recommended Care Products": "பரிந்துரைக்கப்பட்ட பராமரிப்புப் பொருட்கள்",
  "Disease-Matched Treatments": "நோய்க்குப் பொருத்தமான சிகிச்சைகள்",
  "Preventive Crop Care": "தடுப்பு பயிர் பராமரிப்பு",
  "View All Matching": "பொருந்தும் அனைத்தையும் பார்க்கவும்",
  "Matched products selected to treat and protect against the detected condition.": "கண்டறியப்பட்ட நிலைக்கு சிகிச்சையளிக்கவும் பாதுகாக்கவும் தேர்ந்தெடுக்கப்பட்ட பொருட்கள்.",
  "Keep your crops strong and disease-free with these preventive care products.": "இந்த தடுப்பு பராமரிப்புப் பொருட்களால் உங்கள் பயிர்களை ஆரோக்கியமாக வைத்திருங்கள்.",
  "The items in your cart are no longer available.": "உங்கள் கார்ட்டில் உள்ள சில பொருட்கள் தற்போது கிடைக்கவில்லை."
};
    const reverseTranslations = Object.fromEntries(
        Object.entries(translations).map(([en, ta]) => [ta, en])
    );

    const STORAGE_KEY = "agronest_language";

    function normalize(text) {
        return text.replace(/\s+/g, " ").trim();
    }

    function translateNode(node, toTamil) {
        const raw = normalize(node.nodeValue || "");
        if (!raw) return;

        const map = toTamil ? translations : reverseTranslations;
        const translated = map[raw];
        if (!translated) return;

        // Preserve the original whitespace around the text node.
        const leading = (node.nodeValue.match(/^\s*/) || [""])[0];
        const trailing = (node.nodeValue.match(/\s*$/) || [""])[0];
        node.nodeValue = leading + translated + trailing;
    }

    function translateAttributes(toTamil) {
        const map = toTamil ? translations : reverseTranslations;
        document.querySelectorAll("input, textarea, button, a, img").forEach(el => {
            ["placeholder", "title", "alt", "aria-label"].forEach(attr => {
                if (!el.hasAttribute(attr)) return;
                const value = normalize(el.getAttribute(attr));
                if (map[value]) el.setAttribute(attr, map[value]);
            });
        });
    }

    function changeProductLanguage(language) {
        const useTamil = language === "ta";

        document.querySelectorAll(".product-name, .product-description").forEach(element => {
            const english = element.dataset.en || element.textContent.trim();
            const tamil = element.dataset.ta || english;
            element.textContent = useTamil ? tamil : english;
        });

        document.querySelectorAll(".product-description").forEach(element => {
            const english = element.dataset.en || "";
            const tamil = element.dataset.ta || english;
            element.setAttribute("title", useTamil ? tamil : english);
        });

        document.querySelectorAll("img[data-en-alt]").forEach(img => {
            const english = img.dataset.enAlt;
            const tamil = img.dataset.taAlt;
            if (english) img.alt = useTamil ? (tamil || english) : english;
        });
    }

    function applyLanguage(lang) {
        const toTamil = lang === "ta";
        document.documentElement.lang = toTamil ? "ta" : "en";
        document.documentElement.dataset.language = lang;
        localStorage.setItem(STORAGE_KEY, lang);

        const walker = document.createTreeWalker(
            document.body,
            NodeFilter.SHOW_TEXT,
            {
                acceptNode(node) {
                    const parent = node.parentElement;
                    if (!parent) return NodeFilter.FILTER_REJECT;
                    if (["SCRIPT", "STYLE", "NOSCRIPT"].includes(parent.tagName)) {
                        return NodeFilter.FILTER_REJECT;
                    }
                    if (parent.closest("[data-no-translate]")) {
                        return NodeFilter.FILTER_REJECT;
                    }
                    return NodeFilter.FILTER_ACCEPT;
                }
            }
        );

        const nodes = [];
        while (walker.nextNode()) nodes.push(walker.currentNode);
        nodes.forEach(node => translateNode(node, toTamil));
        translateAttributes(toTamil);
        changeProductLanguage(lang);

        document.querySelectorAll(".lang-btn").forEach(btn => {
            btn.classList.toggle("active", btn.dataset.lang === lang);
            btn.setAttribute("aria-pressed", btn.dataset.lang === lang ? "true" : "false");
        });
    }

    function init() {
        const saved = localStorage.getItem(STORAGE_KEY) || "en";

        document.querySelectorAll(".lang-btn").forEach(btn => {
            btn.addEventListener("click", () => applyLanguage(btn.dataset.lang));
        });

        applyLanguage(saved);

        // Translate flash messages and other DOM content inserted after page load.
        const observer = new MutationObserver(mutations => {
            if (localStorage.getItem(STORAGE_KEY) !== "ta") return;
            mutations.forEach(mutation => {
                mutation.addedNodes.forEach(node => {
                    if (node.nodeType === Node.TEXT_NODE) {
                        translateNode(node, true);
                    } else if (node.nodeType === Node.ELEMENT_NODE) {
                        const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
                        const nodes = [];
                        while (walker.nextNode()) nodes.push(walker.currentNode);
                        nodes.forEach(n => translateNode(n, true));
                        translateAttributes(true);
                        changeProductLanguage("ta");
                    }
                });
            });
        });
        observer.observe(document.body, { childList: true, subtree: true });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }

    window.AgroNestI18n = { applyLanguage };
})();
