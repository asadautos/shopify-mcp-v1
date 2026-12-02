import {registerRoot, Composition, AbsoluteFill, useCurrentFrame, interpolate} from 'remotion';
import React from 'react';
const Test = () => {
  const f = useCurrentFrame();
  return <AbsoluteFill style={{background:'#111',justifyContent:'center',alignItems:'center'}}>
    <div style={{color:'white',fontSize:90,fontFamily:'sans-serif',opacity:interpolate(f,[0,15],[0,1],{extrapolateRight:'clamp'})}}>Asad Autos test</div>
  </AbsoluteFill>;
};
const Root = () => <Composition id="Test" component={Test} durationInFrames={60} fps={30} width={1080} height={1920}/>;
registerRoot(Root);
