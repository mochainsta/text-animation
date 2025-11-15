import React from 'react';
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { z } from 'zod';

export const textAnimationSchema = z.object({
  content: z.object({
    text: z.string().describe('表示するテキスト'),
  }).describe('📝 コンテンツ設定'),
  colors: z.object({
    backgroundColor: z.string().describe('背景色（カラーコード）'),
    textColor: z.string().describe('文字色（カラーコード）'),
  }).describe('🎨 色設定'),
  style: z.object({
    fontSize: z.number().min(10).max(300).describe('フォントサイズ（px）'),
  }).describe('✨ スタイル設定'),
});

export type TextAnimationProps = z.infer<typeof textAnimationSchema>;

export const TextAnimation: React.FC<TextAnimationProps> = ({
  content,
  colors,
  style,
}) => {
  const { text } = content;
  const { backgroundColor, textColor } = colors;
  const { fontSize } = style;
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const characters = text.split('');

  return (
    <AbsoluteFill
      style={{
        backgroundColor,
        justifyContent: 'center',
        alignItems: 'center',
        fontFamily: 'Arial Black, sans-serif',
        fontWeight: 900,
      }}
    >
      <div
        style={{
          display: 'flex',
          fontSize,
          color: textColor,
          textShadow: '2px 2px 4px rgba(0, 0, 0, 0.3)',
        }}
      >
        {characters.map((char, index) => {
          const delay = index * 3;
          const animationStart = delay;

          const jumpProgress = spring({
            frame: frame - animationStart,
            fps,
            config: {
              damping: 15,
              mass: 0.5,
              stiffness: 100,
            },
          });

          const translateY = interpolate(
            jumpProgress,
            [0, 1],
            [200, 0],
            {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            }
          );

          const opacity = interpolate(
            frame - animationStart,
            [0, 10],
            [0, 1],
            {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            }
          );

          return (
            <span
              key={index}
              style={{
                display: 'inline-block',
                transform: `translateY(${translateY}px)`,
                opacity,
                marginRight: char === ' ' ? '20px' : '0',
              }}
            >
              {char}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
