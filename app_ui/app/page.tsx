"use client"
import { useState, useEffect } from "react"

export default function Home(){
  const [error, setError] = useState<string|null>(null)
  const [sessionID, setSessionID] = useState<string|null>(null)
  const [urls, setUrls] = useState<string>("")
  const [isDownloading, setIsDownloading] = useState<boolean>(false)

  useEffect(() => {
    const createSession = async () => {
      const getSession = sessionStorage.getItem("session_id")
      if(getSession){
        setSessionID(getSession)
        return
      }
      const response = await fetch("http://localhost:8000/sessions", {
        method: "POST",
      })
      const data = await response.json()
      if (response.status === 201){
        setSessionID(data.session_id)
        sessionStorage.setItem("session_id", data.session_id)
      }else{
        setError("Failed to create session. Please try again.")
      }
    }
    createSession()
  }, [])

  const downloadAudio = async () => {
    setIsDownloading(true)
    setError(null)
    if (urls.trim() === ""){
      setError("Please enter at least one URL.")
      setIsDownloading(false)
      return
    }
    const urlList = urls.split("\n").map(url => url.trim()).filter(url => url !== "")
    if (urlList.length === 0){
      setError("Please enter at least one valid URL.")
      setIsDownloading(false)
      return
    }
    const response = await fetch("http://localhost:8000/audio/download", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        session_id: sessionID,
        urls: urlList
      })
    })
    if (response.status === 200){
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "audio_downloads.zip";
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      setUrls("");
    }else{
      setError("Failed to start download. Please try again.")
    }
    setIsDownloading(false)
  }

  return (
    <div className="w-screen h-screen flex flex-col">
      <h1 className="text-center text-5xl mt-10"><span className="border-b-4 border-blue-600">Music Downloader</span></h1>
      <p className="text-center my-10 text-2xl">Just paste the links of a YouTube video in a new line and click download!</p>
      <div className="my-auto mx-auto">
        <textarea rows={10} cols={100} value={urls} onChange={(e) => {setUrls(e.target.value); setError(null)}} className="bg-white text-black border-4 border-blue-600 p-2" placeholder="Enter each link in a new line"></textarea>
      </div>
      <div className="mb-15 mx-auto">
      {isDownloading ? (
        <div className="flex items-center space-x-2">
          <svg className="animate-spin h-6 w-6 text-blue-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"></path>
          </svg>
          <span className="text-blue-600 font-semibold">Downloading...</span>
        </div>
          ) : (
            <button className="cursor-pointer border-2 border-blue-600 p-2 font-semibold hover:bg-white hover:text-blue-600" onClick={downloadAudio}>Download</button>
          )}
      </div>
      {error && <p className="text-center text-red-600 my-5">{error}</p>}
    </div>
  )
} 