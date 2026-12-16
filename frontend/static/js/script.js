document.addEventListener("DOMContentLoaded", function () {

    const menuButton = document.getElementById("drop-down-button");
    const navButtons = document.getElementById("nav-buttons");

    if (menuButton && navButtons) {

        menuButton.addEventListener("click", function () {

            navButtons.classList.toggle("active");

            const isOpen = navButtons.classList.contains("active");

            menuButton.setAttribute("aria-expanded", isOpen);

        });

        navButtons.querySelectorAll("a").forEach(function (link) {

            link.addEventListener("click", function () {

                navButtons.classList.remove("active");
                menuButton.setAttribute("aria-expanded", "false");

            });

        });

    }


    const booksTable = document.getElementById("books-table-body");

    if (booksTable) {

        getBooks();
        getDashboard();

        setInterval(getDashboard, 10000);

    }

});


let selectedBookId = null;


async function addBook() {

    const title = document.getElementById("title-input").value.trim();
    const author = document.getElementById("author-input").value.trim();
    const genre = document.getElementById("genre-input").value.trim();
    const bookDate = document.getElementById("date-input").value.trim();

    const isEditing = selectedBookId !== null;

    const url = isEditing
        ? `/api/books/${selectedBookId}`
        : "/api/books";

    const method = isEditing ? "PUT" : "POST";

    if (!title || !author || !genre || !bookDate) {

        alert("Please complete all fields.");
        return;

    }

    try {

        const response = await fetch(url, {

            method: method,

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                title: title,
                author: author,
                genre: genre,
                date: bookDate
            })

        });

        const result = await response.json();

        if (!response.ok) {

            alert(result.error || result.message || "Unable to save book.");
            return;

        }

        alert(result.message || "Book saved successfully!");

        clearBookForm();

        getBooks();
        getDashboard();

    } catch (error) {

        console.error("Error saving book:", error);
        alert("Something went wrong. Please try again.");

    }

}

function clearBookForm() {

    document.getElementById("title-input").value = "";
    document.getElementById("author-input").value = "";
    document.getElementById("genre-input").value = "";
    document.getElementById("date-input").value = "";

    selectedBookId = null;

    document.getElementById("form-title").textContent = "Add Book";
    document.getElementById("submit-button").textContent = "Add Book";

}

async function getBooks() {

    try {

        const response = await fetch("/api/books");

        if (!response.ok) {
            throw new Error("Unable to retrieve books.");
        }

        const books = await response.json();

        const table = document.getElementById("books-table-body");

        if (!table) return;

        table.innerHTML = "";

        books.forEach(function (book) {

            const row = document.createElement("tr");

            const id = document.createElement("td");
            const title = document.createElement("td");
            const author = document.createElement("td");
            const genre = document.createElement("td");
            const date = document.createElement("td");
            const action = document.createElement("td");

            id.textContent = book.id;
            title.textContent = book.title;
            author.textContent = book.author;
            genre.textContent = book.subject;
            date.textContent = book.date;

            // EDIT BUTTON
            const editButton = document.createElement("button");

            editButton.textContent = "Edit";
            editButton.classList.add("edit-button");

            editButton.onclick = function () {
                editBook(book.id);
            };

            // DELETE BUTTON
            const deleteButton = document.createElement("button");

            deleteButton.textContent = "Delete";
            deleteButton.classList.add("delete-button");

            deleteButton.onclick = function () {
                deleteBook(book.id);
            };

            action.classList.add("action-buttons");

            action.append(editButton, deleteButton);

            row.append(id, title, author, genre, date, action);

            table.appendChild(row);

        });

    } catch (error) {

        console.error("Error retrieving books:", error);

    }

}


async function editBook(id) {

    try {

        const response = await fetch("/api/books");

        if (!response.ok) {
            throw new Error("Unable to retrieve books.");
        }

        const books = await response.json();

        const book = books.find(function (book) {
            return Number(book.id) === Number(id);
        });

        if (!book) {

            alert("Book not found!");
            return;

        }

        selectedBookId = id;

        // Display existing information
        document.getElementById("title-input").value = book.title;
        document.getElementById("author-input").value = book.author;
        document.getElementById("genre-input").value = book.subject;
        document.getElementById("date-input").value = book.date;

        // Change form labels
        document.getElementById("form-title").textContent = "Edit Book";
        document.getElementById("submit-button").textContent = "Update Book";

        // Scroll to form
        const form = document.querySelector(".add-book");

        if (form) {

            form.scrollIntoView({
                behavior: "smooth"
            });

        }

    } catch (error) {

        console.error("Error editing book:", error);
        alert("Unable to retrieve book information.");

    }

}



async function deleteBook(id) {

    const confirmDelete = confirm(
        "Are you sure you want to delete this book?"
    );

    if (!confirmDelete) return;

    try {

        const response = await fetch(`/api/books/${id}`, {
            method: "DELETE"
        });

        const result = await response.json();

        if (!response.ok) {

            alert(result.error || result.message || "Unable to delete book.");
            return;

        }

        alert(result.message || "Book deleted successfully!");

        // Clear form if deleted book is being edited
        if (Number(selectedBookId) === Number(id)) {

            clearBookForm();

        }

        getBooks();
        getDashboard();

    } catch (error) {

        console.error("Error deleting book:", error);
        alert("Unable to delete book.");

    }

}


async function getDashboard() {

    try {

        const response = await fetch("/api/dashboard");

        if (!response.ok) {
            throw new Error("Unable to retrieve dashboard data.");
        }

        const data = await response.json();

        const totalBooks = document.getElementById("total-books");

        if (totalBooks) {
            totalBooks.textContent = data.total_books ?? 0;
        }

        const totalUsers = document.getElementById("total-users");

        if (totalUsers) {
            totalUsers.textContent = data.total_users ?? 0;
        }

        const booksBorrowed = document.getElementById("books-borrowed");

        if (booksBorrowed) {
            booksBorrowed.textContent =
                data.books_borrowed ?? data.total_borrowed ?? 0;
        }

        const booksAvailable = document.getElementById("books-available");

        if (booksAvailable) {
            booksAvailable.textContent = data.books_available ?? 0;
        }

    } catch (error) {

        console.error("Dashboard error:", error);

    }

}
