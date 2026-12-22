import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
k=Kokoro("kokoro.onnx","voices.bin")
L=[("a","Eleven forty-seven. You're closed.",1.0),("b","Your inbox isn't.",.95),("c","We find the busywork A.I. can handle,",1.0),("d","and set it up with you.",.97),("e","You get the final say.",.95),("f","A.I. Is The Business.",1.03),("g","A.I. consulting for work and life.",1.12)]
for i,t,s in L:
    print(i,k.tokenizer.phonemize(t,"en-us"))
    a,sr=k.create(t,voice="af_heart",speed=s,lang="en-us"); a=np.asarray(a)
    on=np.where(np.abs(a)>.01)[0]; a=a[max(0,on[0]-int(.02*sr)):on[-1]+int(.12*sr)]
    sf.write(f"vo/{i}.wav",a,sr); print("  ",round(len(a)/sr,2),sr)
