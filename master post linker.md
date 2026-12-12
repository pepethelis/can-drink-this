### own reviews that’s not in master post 
```dataview
LIST
FROM "content/reviews/own"
WHERE !contains(file.inlinks, link("content/posts/master post"))
SORT file.name
```
