# Use a modern, slim Python image
FROM python:3.10-slim

# Set the working directory inside the container
WORKDIR /app

# Copy and install Python dependencies
COPY requirements.txt .
# We update pip first, then install from requirements.txt
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy the rest of the backend source code into the container
COPY . .

# Expose the port FastAPI will run on
EXPOSE 8000

# The command to run the application using uvicorn
# --host 0.0.0.0 makes it accessible from outside the container
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

