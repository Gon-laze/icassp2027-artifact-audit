#this code extracts URLs and DOIs from the full list of data availability statements and cleans them up to get them in a correct format

library(tidyverse)
full_list <- read.csv("data/raw/original_coded_set.csv")

#find and extract urls matching the pattern
url_pattern <- "http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))*"

url_list <- full_list %>% 
  mutate(url = str_extract_all(full_list$data_statement, url_pattern)) %>% #extracts urls
  unnest(url) %>%  # separates out multiple urls when they exist
  select(-notes, -repository) %>% #keep just the columns we want
  filter(!grepl("doi", url)) #remove those with DOIs since they'll be handled separately

#remove extraneous end punctuation
url_list$url <- gsub("\\.$", "", url_list$url)
url_list$url <- gsub("\\,$", "", url_list$url)
url_list$url <- gsub("\\;$", "", url_list$url)
url_list$url <- gsub("\\]$", "", url_list$url)
url_list$url <- gsub("\\)$", "", url_list$url)

#save those with a url
write.csv(url_list, "data/raw/url_list.csv")


#now to find the DOIs
doi_pattern <- "10\\.[0-9]*/[a-zA-Z0-9_\\.\\-\\/:]*"
doi_list <- full_list %>% 
  mutate(doi = str_extract_all(full_list$data_statement, doi_pattern)) %>% #extracts urlss
  unnest(doi) %>%  # separates out multiple urls when they exist
  select(-notes, -repository) #keep just the columns we want

#remove extraneous ending periods
doi_list$doi <- gsub("\\.$", "", doi_list$doi)

#create the standard doi url
doi_list$doi_url <- paste("http://dx.doi.org/", doi_list$doi, sep = "")
write.csv(doi_list, "data/raw/doi_list.csv")


