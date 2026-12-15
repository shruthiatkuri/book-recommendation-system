from fastapi import FastAPI
from app.routers import books, myshelf, reviews, authentication, ingestion, recommendations


app=FastAPI(title='Book Recommendation')



@app.get("/")
def root():
    return {"message":"Book API is working!"}

app.include_router(authentication.router)
app.include_router(books.router)
app.include_router(myshelf.router)
app.include_router(reviews.router)
app.include_router(ingestion.router)
app.include_router(recommendations.router)

    
 