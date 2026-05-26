let mode = "encrypt";

const form =
document.getElementById("secureForm");

const progress =
document.querySelector(".progress");

const message =
document.getElementById("message");

function setEncrypt(){

mode = "encrypt";

document.getElementById("submitBtn")
.innerText = "Encrypt File";

document.getElementById("title")
.innerText =
"Enterprise Encryption Dashboard";
}

function setDecrypt(){

mode = "decrypt";

document.getElementById("submitBtn")
.innerText = "Decrypt File";

document.getElementById("title")
.innerText =
"Enterprise Decryption Dashboard";
}

form.addEventListener("submit",
async(e)=>{

e.preventDefault();

progress.style.width = "30%";

const formData = new FormData(form);

let url = "/encrypt";

if(mode === "decrypt"){
url = "/decrypt";
}

try{

const response = await fetch(url,{
method:"POST",
body:formData
});

progress.style.width = "100%";

if(mode === "encrypt"){

const result =
await response.json();

message.innerHTML =
`
<div class="success-box">
✔ File Encrypted Successfully
</div>
`;

}

else{

if(!response.ok){

const error =
await response.json();

message.innerHTML =
`
<div class="error-box">
❌ ${error.error}
</div>
`;

progress.style.width = "0%";

return;
}

const blob =
await response.blob();

const downloadUrl =
window.URL.createObjectURL(blob);

const a =
document.createElement("a");

a.href = downloadUrl;

a.download = "decrypted_file";

document.body.appendChild(a);

a.click();

a.remove();

message.innerHTML =
`
<div class="success-box">
✔ File Decrypted Successfully
</div>
`;

}

form.reset();

setTimeout(()=>{

location.reload();

},2000);

}

catch(error){

message.innerHTML =
`
<div class="error-box">
❌ Operation Failed
</div>
`;

}

});
