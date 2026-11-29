import type {ReactNode} from 'react';
import {createComponentImplementation} from '@a2ui/react';
import {SurfaceContainerApi, type SurfaceContainerProps} from './surface-container.schema.js';

type SurfaceContainerViewProps = Omit<SurfaceContainerProps, 'child'> & {children?: ReactNode};

export function SurfaceContainerView({
  container = 'lowest',
  shape = 'large',
  padding = 'medium',
  elevation = 'level0',
  children,
}: SurfaceContainerViewProps) {
  return (
    <div
      className="gm-surface"
      data-container={container}
      data-shape={shape}
      data-padding={padding}
      data-elevation={elevation}
    >
      {children}
    </div>
  );
}

export const SurfaceContainer = createComponentImplementation(
  SurfaceContainerApi,
  ({props, buildChild}) => (
    <SurfaceContainerView
      container={props.container}
      shape={props.shape}
      padding={props.padding}
      elevation={props.elevation}
    >
      {buildChild(props.child)}
    </SurfaceContainerView>
  ),
);
