import React from 'react';
import { Composition } from 'remotion';
import { TextAnimation, textAnimationSchema } from './TextAnimation';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="TextAnimation"
        component={TextAnimation}
        durationInFrames={150}
        fps={30}
        width={1920}
        height={1080}
        schema={textAnimationSchema}
        defaultProps={{
          content: {
            text: 'テキストアニメーション',
          },
          colors: {
            backgroundColor: '#CC9900',
            textColor: '#FFFFFF',
          },
          style: {
            fontSize: 80,
          },
        }}
      />
    </>
  );
};
